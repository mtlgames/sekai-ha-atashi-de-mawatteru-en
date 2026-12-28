"""Phase 4. Read the original disc even when work/ contains a previous build."""
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import dtbl
import extract as ex
import rls


@pytest.fixture(scope="module")
def disc():
    files = dict(ex.leaves())
    assert len(files) == 2675 + 2
    return files


@pytest.fixture(scope="module")
def sources(disc):
    return list(ex.sources(disc.items()))


def test_script_files(disc):
    """Every original row is checked in. Translation edits affect only the en column."""
    docs = ex.documents(disc.items())
    folder = ex.ROOT / "script"
    assert {p.stem for p in folder.glob("*.tsv")} == docs.keys()
    ids = set()
    escapes = Counter()
    for name, expected in docs.items():
        lines = (folder / f"{name}.tsv").read_text(encoding="utf-8").splitlines()
        assert len(lines) == len(expected), name
        assert tuple(lines[0].split("\t")) == expected[0]
        for line, want in zip(lines[1:], expected[1:]):
            row = line.split("\t")
            if name != "data":
                row[ex.HEADER.index("en")] = ""
            assert tuple(row) == want, (name, want[0])
            assert row[0] not in ids
            ids.add(row[0])
            escapes.update(re.findall(r"\[[0-9A-F]{2}\]", want[3 if name == "data" else 4]))
    assert escapes == {"[FE]": 3}
    assert len(ids) == 7398
    assert Counter(row[-1] for row in docs["data"][1:]) == {
        "empty": 138, "zero placeholder": 238, "layout controls": 38, "name-entry grid": 5,
    }


def test_roundtrip_all_copies(sources, disc):
    logical, physical = Counter(), Counter()
    seen = set()
    for paths, canonical, slots in sources:
        for path in paths:
            assert path not in seen
            seen.add(path)
            data = disc[path]
            # PROG_MESS omits only the archive's final alignment.
            assert canonical == data.ljust(len(canonical), b"\0"), path
            end = 0
            rebuilt = bytearray(data)
            for slot in sorted(slots, key=lambda s: s.offset):
                start = slot.offset
                assert end <= start < start + slot.size <= len(data), slot.key
                end = start + slot.size
                raw = slot.raw(data)
                table = ex.codec(slot.encoding)
                text, used = table.decode(raw, length=len(raw))
                assert used == len(raw) and table.encode(text) == raw, (path, slot.key)
                if path.endswith(".rls"):
                    # Empty choice operands have a second NUL before 01 alignment.
                    block = table.encode(text) + (b"\0" if raw else b"\0\0")
                    rebuilt[start:end] = block.ljust(slot.size, b"\1")
                else:
                    rebuilt[start:end] = table.encode(text).ljust(slot.size, b"\0")
                physical[slot.key[0]] += 1
                if path == paths[0]:
                    logical[slot.key[0]] += 1
            assert rebuilt == data, path
    assert logical == dict(s=3726, m=545, r=3071, e=55, x=1)
    assert physical == dict(s=7452, m=1635, r=6142, e=55, x=1)
    assert len(seen) == 2 * (5 + 33) + 3 * 10 + 2


def test_event_ranges_and_targets(sources):
    totals = []
    for paths, data, slots in sources:
        if not paths[0].endswith(".rls"):
            continue
        script = rls.Script(data)
        starts = {ins.off for ins in script.code}
        targets = [v for ins in script.code for k, v in ins.args if k == rls.T]
        assert set(targets) <= starts
        assert script.header[0] in starts
        # Walk operand widths independently of Script.strings().
        ranges = []
        pos = rls.HEADER
        for ins in script.code:
            assert pos == ins.off
            pos += 4
            for kind, value in ins.args:
                if kind == rls.S:
                    stop = (data.index(0, pos) + 4) & ~3
                    ranges.append((pos, stop - pos))
                    pos = stop
                else:
                    pos += 4
        assert pos == len(data)
        assert ranges == [(s.offset, s.size) for s in slots]
        totals.append((len(slots), len(targets)))
    assert sorted(totals) == sorted([(538, 58), (519, 507), (954, 708), (1129, 1125), (586, 331)])


def test_dtbl_ranges(sources):
    for paths, data, slots in sources:
        if paths[0].startswith(ex.MESSAGE):
            header = data.index(b"DTBL")
            size, count = struct.unpack_from("<II", data, header + 4)
            assert len(slots) == count
            pos = header + 12
            for i, slot in enumerate(slots):
                assert pos == slot.offset == struct.unpack_from("<I", data, 4 * i)[0]
                raw = slot.raw(data)
                assert slot.size == (len(raw) + 2 if raw else 4)
                pos += slot.size
            assert pos == header + size and not any(data[pos:])
        elif paths[0].startswith(ex.RECORD):
            member = int(paths[0].split("/")[-1])
            size, count = struct.unpack_from("<II", data, 4)
            assert not any(data[size:])
            stride, rem = divmod(size - 12, count)
            assert rem == 0
            # Check the unclaimed parts of every record, including binary-only tables,
            # for even a single terminated kana or full-width punctuation character.
            rest = bytearray(data)
            for slot in slots:
                assert (slot.offset - 12) % stride + slot.size <= stride
                assert dtbl.text_at(data, slot.offset) == slot.raw(data).decode(ex.WIDE)
                rest[slot.offset:slot.offset+slot.size] = bytes(slot.size)
            assert not re.search(rb"(?:[\x41-\xf6]\x30|[\x01-\x5e]\xff)\0\0", rest), member


def test_elf_references(disc):
    elf = disc[ex.ELF]
    # File offsets of addiu instructions using the low half of each string address.
    uses = (0xF50, 0x1294, 0x36CD0, 0x36D58, 0x374A0, 0x375E4, 0x3C788, 0x3C7A0,
            0x71B6C, 0x75E50, 0x7A804, 0x7CB40, 0x83238, 0x832C0, 0x83910,
            0x84704, 0x86CC8, 0x96298, 0x962AC, 0x962C0, 0x973E8, 0x976E8,
            0x977EC, 0x9A678)
    targets = set()
    for pos in uses:
        word, = struct.unpack_from("<I", elf, pos)
        assert word >> 26 == 9, hex(pos)
        reg = (word >> 21) & 31
        # Find the preceding lui for the base register. addiu sign-extends the low half.
        high = next(w & 0xFFFF for w, in reversed(list(struct.iter_unpack("<I", elf[pos-64:pos])))
                    if w >> 16 == 0x3C00 + reg)
        address = (high << 16) + struct.unpack_from("<h", elf, pos)[0]
        targets.add(address - 0x08804000 + 0x54)
    assert targets == {s.offset for s in ex.system(elf) if not s.reason}


def candidates(data, names, enc):
    for m in names.finditer(data):
        yield m.start(), m.end(), m[0].decode(enc)
    # Give the regex engine a narrow first-byte set even on large graphics files.
    if enc == ex.SJIS:
        unit = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96])"
        runs = re.finditer(unit + unit + b"{3,}", data)
    else:
        runs = re.finditer(rb"\x30(?:[\x41-\xf6]\x30){3,}", data)
    for m in runs:
        start = m.start()
        if enc == ex.WIDE:
            start -= 1
            if start < 0 or not 0x41 <= data[start] <= 0xF6:
                start += 2
        text = data[start:m.end()].decode(enc)
        if len(set(text)) >= 4:
            yield start, m.end(), text


def test_unmasked_scan(disc, sources):
    """Look for unaccounted runs in every leaf, including inside recognised files."""
    ranges = {path: [(s.offset, s.offset + s.size) for s in slots]
              for paths, _, slots in sources for path in paths}
    names = ("アンジェラ", "ピンク", "グラスランド", "ワーネコ", "セキドメ草", "ジゴクイヌ")
    ignored = Counter()
    for enc in (ex.SJIS, ex.WIDE):
        scan = re.compile(b"|".join(re.escape(n.encode(enc)) for n in names))
        for path, data in disc.items():
            for start, end, text in candidates(data, scan, enc):
                if any(lo <= start and end <= hi for lo, hi in ranges.get(path, ())):
                    continue
                if path == ex.ELF and start in (0xA56A2, 0xA58A2, 0xADD35, 0xADEC9):
                    ignored["conversion maps"] += 1
                elif path.startswith("FONT/128DPI") and text.startswith("ぁあぃい"):
                    ignored["PGF maps"] += 1
                elif data.startswith(b"MIG.") and text == "カットイン" and b".tga\0" in data[end:end+20]:
                    ignored["art filenames"] += 1
                elif data.startswith(b"MIG.") and (Path(path).name, start) in {
                    ("055_char_023.gim", 0x1ACD1), ("101_char_069.gim", 0x1E835),
                    ("012_up_char_12.gim", 0x42DE),
                }:
                    ignored["pixels"] += 1
                elif (path, start) in {("SOUND/VL.BIN/498", 0xB6B4), ("SOUND/VL.BIN/507", 0xAB52)}:
                    ignored["audio"] += 1
                else:
                    pytest.fail(f"{path} at {start:#x}: {text[:30]!r} outside text ranges")
    assert ignored == {"art filenames": 12, "PGF maps": 3, "conversion maps": 4, "pixels": 5, "audio": 2}
