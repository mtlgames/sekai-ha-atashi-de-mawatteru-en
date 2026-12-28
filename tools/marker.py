"""Diagnostic build. Each three-digit base-36 ID maps to one logical translation row."""
import re
from pathlib import Path

import build
import extract
import fontbin
import insert

QA = build.ROOT / "work/qa/marker"
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
BRACKETS = ("[]", "()", "{}")  # independent file, FIRST.BIN, PROG_MESS
PAIRS = {"Po": "\ue000", "ti": "\ue001", "on": "\ue002"}
FONT_PATHS = ("FONT/FONT.BIN.GZ", extract.FIRST + "006_FONT.BIN")
# The single-glyph unit suffixes don't have room for brackets or even three digits.
UNITS = dict(zip(("m037_105", "m037_106", "m037_107", "m038_051", "m041_070",
                  "m041_071", "m041_072", "m043_029", "m043_031"), "/+G|:!g.I"))


def rows():
    entries = {}
    for file in sorted((build.ROOT / "script").glob("*.tsv")):
        if file.name == "data.tsv":
            continue
        for line in file.read_text(encoding="utf8").splitlines()[1:]:
            key, _, _, _, jp, _, box = line.split("\t")
            entries[key] = jp, box
    return entries


def ids(entries):
    return {k: "".join(DIGITS[n // unit % 36] for unit in (1296, 36, 1))
            for n, k in enumerate(sorted(entries), 1)}


def label(slot, tag, jp, copy, data):
    left, right = BRACKETS[copy]
    marker = left + tag + right
    if slot.box == "dialogue":
        prefix = "%X0004%n" + marker + " Mia%X0108" if "%n" in jp else ""
        if slot.key == "s000_00E04":
            return prefix + "\\".join([marker + " The quick brown fox jumps."] * 6)
        if data[slot.offset-4:slot.offset] == b"\x03\0\0\0":
            return marker + " The quick\\brown fox jumps."
        return prefix + marker + " The quick brown fox jumps."
    if slot.box == "choice":
        return marker + " Pick me"
    if slot.key.startswith("m"):
        if slot.key in UNITS:
            return UNITS[slot.key]
        if slot.key.startswith("m037_") and int(slot.key[-3:]) in (*range(41, 44), *range(59, 66), 82, 53, 54):
            return tag[-2:]
        if slot.key in ("m038_030", "m038_031", "m038_032", "m041_047", "m041_048", "m041_069"):
            return tag[-2:]
        if slot.key in ("m045_000", "m045_001"):
            return marker + " Win"
        return marker
    if slot.key.startswith("r"):
        if slot.key == "r006_000_000":
            return marker + " " + "".join(PAIRS.values())
        cap = slot.size // 2 - 1
        if cap < 5:
            return tag
        if slot.box.endswith(("_name", "_short")):
            return (marker + " Westward")[:min(cap, 13)]
        if slot.box.startswith(("r005", "r006", "r015", "r033", "r035")):
            return marker + " A quick"
        return marker + " A quick\\fox"
    if slot.box == "fragment":
        return tag[-1]
    if slot.box == "save":
        return marker + " " + " ".join(re.findall(r"%[0-9]*[ds]", jp))
    return marker


def build_markers(out):
    entries = rows()
    tags = ids(entries)
    leaves, system, report = {}, {}, {}
    for paths, data, slots in extract.sources():
        for copy, path in enumerate(paths):
            edits = {}
            for slot in slots:
                if slot.key in entries:
                    jp, _ = entries[slot.key]
                    text = label(slot, tags[slot.key], jp, copy, data)
                    edits[slot.key] = text.encode(slot.encoding)
                    if not copy:
                        report[slot.key] = text
                elif not slot.reason and slot.raw(data):
                    raise ValueError(f"unclassified: {slot.key}")
            if not edits:
                continue
            body = insert.rebuild(paths[0], data, slots, edits)
            if path == extract.ELF:
                system["/PSP_GAME/SYSDIR/EBOOT.BIN"] = insert.sign(body)
            elif path == extract.SFO:
                system["/PSP_GAME/PARAM.SFO"] = body
            else:
                leaves[path] = body
    if report.keys() != entries.keys() or len(set(tags.values())) != len(entries):
        raise ValueError("incomplete or duplicate markers")
    fonts = set(FONT_PATHS)

    def apply(path, raw):
        if path in fonts:
            fonts.remove(path)
            return fontbin.Font(raw).pairs(PAIRS)
        return leaves.pop(path, raw)

    build.build_image(Path(out), apply, system)
    if fonts:
        raise ValueError(f"unwritten fonts: {fonts}")
    if leaves:
        raise ValueError(f"unwritten copies: {list(leaves)}")
    QA.mkdir(parents=True, exist_ok=True)
    with (QA / "ids.tsv").open("w", encoding="utf8") as f:
        print("tag\tid\tmarker", file=f)
        for key in sorted(report):
            print(tags[key], key, report[key], sep="\t", file=f)
    print(f"{len(report)} markers, signed EBOOT verified")
