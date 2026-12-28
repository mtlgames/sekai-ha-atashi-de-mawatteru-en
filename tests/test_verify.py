"""Phase 7. The build checks must catch what the phase 7 review slipped past them."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import english
import extract
import iso9660
import rls
import romdiff
import strtokens
import verify_build

ICON, ROOM = "/PSP_GAME/ICON0.PNG", "/PSP_GAME/USRDIR/ROOM.BIN"


def test_sfo_title_length_includes_nul():
    sfo = bytearray(52)
    struct.pack_into("<III", sfo, 8, 36, 44, 1)
    struct.pack_into("<HHIII", sfo, 20, 0, 0x204, 6, 8, 0)
    sfo[36:42] = b"TITLE\0"
    sfo[44:50] = b"Elise\0"
    slots = list(extract.title(sfo))
    new = bytearray(sfo)
    new[24] = 5
    assert "invalid built SFO" in verify_build.text_problem(extract.SFO, sfo, new, slots, {})


def record(name, lba, size, folder=False):
    out = bytearray(33 + len(name) + (33 + len(name)) % 2)
    out[0] = len(out)
    out[2:18] = iso9660.both(lba) + iso9660.both(size)
    out[25], out[32] = 2 * folder, len(name)
    out[33:33 + len(name)] = name
    return bytes(out)


@pytest.fixture
def images(tmp_path):
    """A small disc and its patch: (original, patched, listings, write log)."""
    disc = bytearray(24 * 2048)
    disc[16 * 2048 + 1:16 * 2048 + 6] = b"CD001"
    disc[16 * 2048 + 80:16 * 2048 + 88] = iso9660.both(24)
    disc[16 * 2048 + 156:16 * 2048 + 190] = record(b"\0", 18, 2048, True)
    for sector, records in ((18, [record(b"PSP_GAME", 19, 2048, True)]),
                            (19, [record(b"ICON0.PNG", 21, 3000), record(b"USRDIR", 20, 2048, True)]),
                            (20, [record(b"ROOM.BIN", 23, 100)])):
        data = b"".join(records)
        disc[sector * 2048:sector * 2048 + len(data)] = data
    old, new, log = tmp_path / "old.iso", tmp_path / "new.iso", tmp_path / "new.writes"
    old.write_bytes(disc)
    writes = []
    iso9660.patch(old, new, {ROOM: b"E" * 3000}, writes)
    import build
    build.log_writes(old, log, writes)
    return (old.read_bytes(), bytearray(new.read_bytes()), verify_build.table(old), verify_build.table(new),
            romdiff.load_writes(log))


def test_clean_patch_passes(images):
    a, b, old, new, writes = images
    problems, changed, _ = verify_build.layout(a, b, old, new)
    assert problems == [] and list(changed) == [ROOM]
    assert romdiff.check(a, b, set(), writes)[0] == []


@pytest.mark.parametrize("where,problem", [
    ("record of an unchanged file, big-endian only", "image changed where nothing may"),
    ("padding after a rebuilt file", "nonzero padding"),
    ("big-endian record of a rebuilt file", "byte orders"),
])
def test_stray_write_fails_both_checks(images, where, problem):
    a, b, old, new, writes = images
    at = {"record of an unchanged file, big-endian only": old[ICON][2] + 9,
          "padding after a rebuilt file": new[ROOM][0] * 2048 + new[ROOM][1],
          "big-endian record of a rebuilt file": new[ROOM][2] + 9}[where]
    b[at] ^= 1
    assert any(problem in p for p in verify_build.layout(a, b, old, new)[0])
    assert romdiff.check(a, b, set(), writes)[0]


def test_write_to_an_unexpected_place_fails(images):
    a, b, old, new, _ = images
    lba, size, pos = new[ROOM]
    b += b[lba * 2048:(lba + 2) * 2048]
    b[pos + 2:pos + 10] = iso9660.both(lba + 2)
    b[16 * 2048 + 80:16 * 2048 + 88] = iso9660.both(len(b) // 2048)
    assert any("appended at sector" in p for p in verify_build.layout(a, b, old, {**new, ROOM: (lba + 2, size, pos)})[0])


SCRIPTS = rls.load_all() if rls.RLS_DIR.is_dir() else {}


@pytest.mark.skipif(not SCRIPTS, reason="work/unpacked absent")
def test_jump_targets_are_compared():
    script = SCRIPTS["000_boss.rls"]
    old = script.data
    strings = {off: text + b"A" * 5 for _, _, off, text in script.strings()}
    built = script.build(strings)
    assert verify_build.script_problem(old, built) is None
    goto = rls.HEADER + 4  # the opening jump
    assert struct.unpack_from("<I", built, goto)[0] == 0x38
    for target in (0xFFFFFFFF, rls.Script(built).code[2].off):  # outside the script, and a wrong instruction
        broken = built[:goto] + struct.pack("<I", target) + built[goto + 4:]
        assert "target" in verify_build.script_problem(old, broken)
    assert "header" in verify_build.script_problem(old, struct.pack("<I", 0x30) + built[4:])
    assert "parse" in verify_build.script_problem(old, built[:0x20] + bytes(4) + built[0x24:])


def test_readback_catches_missing_and_wrong_english():
    paths, data, slots = next(s for s in extract.sources() if extract.ELF in s[0])
    rows = english.read_rows()
    built = bytearray(data)
    translated = [s for s in slots if rows.get(s.key, {}).get("en")]
    assert translated
    for slot in translated:
        built[slot.offset:slot.offset + slot.size] = bytes(slot.size)
    problems = []
    seen, *_ = verify_build.readback(extract.ELF, data, bytes(built), slots, rows, [], [], problems)
    assert not seen and len(problems) == len(translated)
    problems = []
    seen, *_ = verify_build.readback(extract.ELF, data, data, slots, rows, [], [], problems)
    assert len(problems) >= len([s for s in translated if rows[s.key]["en"] != rows[s.key]["jp"]])
    verify_build.counts_by_table(rows, [(paths, slots)], {paths[0]: seen}, problems := [])
    assert any("system" in p for p in problems)


def test_readback_catches_bytes_behind_the_possessive():
    """The slot of "'s" holds A0 and zeros: anything after them was once accepted."""
    _, data, slots = next(s for s in extract.sources() if extract.ELF in s[0])
    rows = english.read_rows()
    slot = next(s for s in slots if s.key == "e0E57D8")
    for tail, wrong in ((bytes(slot.size - 1), 0), (b"\0A".ljust(slot.size - 1, b"\0"), 1)):
        built = bytearray(data)
        built[slot.offset:slot.offset + slot.size] = b"\xa0" + tail
        problems = []
        verify_build.readback(extract.ELF, data, bytes(built), [slot], rows, [], [], problems)
        assert len(problems) == wrong, problems


def test_owner_token_must_stay_free():
    """The possessive is a token without an entry; a pool that runs on into it is an error."""
    data = bytearray(0x44 + 4 * 65536)
    text = 0x44 + 4 * strtokens.POOL[0][0]  # one pool entry: width, "A", zero
    struct.pack_into("<IHH", data, text, english.token_width("A"), ord("A"), 0)
    for last, wrong in ((ord(strtokens.OWNER) - 1, 0), (ord(strtokens.OWNER), 1)):
        for code in range(strtokens.FIRST, last + 1):
            struct.pack_into("<I", data, 0x44 + 4 * code, text)
        problems = []
        verify_build.pool_strings(bytes(data), problems, "font")
        assert len(problems) == wrong, problems[:3]


def test_scan_finds_japanese_without_the_extractor():
    text = "こんにちは".encode("utf-16le") + bytes(2)
    assert verify_build.japanese_in(extract.RECORD + "005", bytes(16) + text)
    assert verify_build.japanese_in(extract.EVENT + "000_boss.rls", bytes(4) + "こんにちは".encode("cp932") + bytes(4))
    assert verify_build.japanese_in("FONT/FONT.BIN.GZ", text) is None
    # an odd offset, no terminator, ASCII-looking bytes (どく), two kanji, bytes that shifted by one look like string
    # tokens (古代 and the four after it), punctuation after the run: always the exact word at the exact offset
    for word, rest in (("こんにちは", ""), ("どく", ""), ("賢さ", ""), ("吹雪", ""), ("逃げ出した", "…"), ("アップルパイ", "☆"),
                       ("古代", ""), ("信念", ""), ("一日", ""), ("自信", ""), ("一目", "")):
        for lead in (16, 15):
            for tail in (bytes(8), b"A\0"):
                data = bytes(lead) + (word + rest).encode("utf-16le") + tail
                assert (lead, word) in verify_build.japanese_in(extract.RECORD + "005", data), (word, lead)


def test_scan_drops_only_shifted_reads_of_verified_text():
    """Tokens one byte off spell kanji. Only text already read back excuses them, and never at its own phase."""
    english_ = "\ue04c\ue074\x5c".encode("utf-16le")
    data = bytes(16) + english_ + bytes(2)
    path, span = extract.RECORD + "005", (16, 16 + len(english_))
    assert verify_build.japanese_in(path, data)
    assert verify_build.japanese_in(path, data, [span]) == []
    assert verify_build.japanese_in(path, data, [(span[0] + 4, span[1])])  # the span must hold the whole run
    data = bytes(16) + "古代".encode("utf-16le") + bytes(2)
    assert verify_build.japanese_in(path, data, [(16, 20)]) == [(16, "古代")]


def test_scan_hits_every_original_japanese_row():
    missed = []
    for paths, data, slots in extract.sources():
        found = verify_build.japanese_runs(paths[0], data)
        if found is None:  # PARAM.SFO is checked whole
            continue
        starts = [at for at, _ in found]
        for slot in slots:
            raw = slot.raw(data)
            text = raw.decode(slot.encoding, errors="replace")
            if len(verify_build.JAPANESE.findall(text)) >= 2 \
                    and not any(slot.offset <= at < slot.offset + len(raw) for at in starts):
                missed.append((slot.key, text))
    assert not missed


def test_hook_code_is_the_reviewed_code(monkeypatch):
    """hook_code.tsv: stub lengths, direct calls and jump targets; a build whose assembly differs must stop."""
    words = strtokens.reviewed_hooks()
    assert strtokens.assemble_hooks() == words
    cave = sorted(a for a in words if a >= strtokens.CAVE)
    assert cave == list(range(strtokens.CAVE, 0x088C02D0, 4))
    stubs = {0x08896C58: 0x088C0144, 0x0889723C: 0x088C01A0, 0x0889732C: 0x088C0208, 0x0881B0CC: 0x088C0270}
    names = {0x0889FF84: 0x114, 0x0889FFA0: 0x154, 0x0889FFBC: 0x188, 0x088A00E0: 0x114, 0x088A00FC: 0x154,
             0x088A0118: 0x188, 0x08857A10: 0x42}  # x of the item catalog's element names, of a monster mimicked
    assert set(words) - set(cave) == {strtokens.CELL, *names, *(site + n for site in stubs for n in (0, 4))}
    assert words[strtokens.CELL] == 0xFF61F8FE  # code A1 keeps U+FF61
    assert {a: words[a] for a in names} == {a: 0x24060000 | x for a, x in names.items()}  # addiu $a2, $zero, x
    for site, stub in stubs.items():
        assert words[site] >> 26 == 2 and words[site + 4] == 0
        assert strtokens.jump_target(words[site], site) == stub
    calls = {a: strtokens.jump_target(words[a], a) for a in cave if words[a] >> 26 == 3}
    assert calls == {0x088C0174: strtokens.CAVE, 0x088C017C: 0x088C0190, 0x088C01D0: strtokens.CAVE,
                     0x088C01D8: 0x088C01EC, 0x088C0238: strtokens.CAVE, 0x088C0240: 0x088C0254}
    jumps = {a: strtokens.jump_target(words[a], a) for a in cave if words[a] >> 26 == 2}
    assert jumps == {0x088C0198: 0x08896C60, 0x088C01F8: 0x08897268, 0x088C0200: 0x08897244, 0x088C0260: 0x08897358,
                     0x088C0268: 0x08897334, 0x088C02C8: 0x0881B0D4}
    assert not [a for a in cave if words[a] & 0xFC00003F == 9]  # no jalr
    branches = [strtokens.jump_target(words[a], a) for a in cave if words[a] >> 26 in (1, 4, 5, 6, 7)]
    assert branches and all(target in words for target in branches)
    elf = next(data for paths, data, _ in extract.sources() if extract.ELF in paths)
    monkeypatch.setattr(strtokens, "assemble_hooks", lambda: words | {0x088C017C: 0x8F990000})
    with pytest.raises(ValueError, match="hook_code.tsv"):
        strtokens.patch_elf(elf)


def test_built_eboot_needs_the_hooks():
    elf = next(data for paths, data, _ in extract.sources() if extract.ELF in paths)
    patched = strtokens.patch_elf(elf)
    assert verify_build.text_problem(extract.ELF, elf, patched, [], {}) is None
    cave = strtokens.CAVE - strtokens.BASE
    broken = {"no hooks": elf, "unused cave space": bytearray(patched), "a hook's jump": bytearray(patched)}
    broken["unused cave space"][cave + 0x400] ^= 1
    broken["a hook's jump"][strtokens.WRAP[0] - strtokens.BASE] ^= 1
    # what keystone sometimes made of `jal label`: the target loaded from $gp, everything after it one word later
    indirect = bytearray(patched)
    call, end = 0x088C017C - strtokens.BASE, 0x088C02D0 - strtokens.BASE
    indirect[call:end + 4] = struct.pack("<II", 0x8F990000, 0x0320F809) + patched[call + 4:end]
    broken["an indirect call"] = indirect
    for name, built in broken.items():
        assert verify_build.text_problem(extract.ELF, elf, bytes(built), [], {}), name
    swallowed = bytearray(elf)  # `j` to the second word of the blit hook
    struct.pack_into("<I", swallowed, 0x100, 0x08000000 | 0x08896C5C >> 2 & 0x3FFFFFF)
    with pytest.raises(ValueError, match="middle of a hook"):
        strtokens.patch_elf(bytes(swallowed))
    moved = bytearray(elf)
    moved[strtokens.WRAP[0] - strtokens.BASE] ^= 1
    with pytest.raises(ValueError, match="expected instructions"):
        strtokens.patch_elf(bytes(moved))
