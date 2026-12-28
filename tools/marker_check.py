"""Phase 5. Verify the signed marker ISO, its cold-boot evidence and every box mapping."""
import hashlib
import subprocess
import sys

from PIL import Image

import arc
import build
import extract
import fontbin
import insert
import iso9660
import layout
import marker

QA = marker.QA
BOXES = build.ROOT / "docs/boxes.tsv"


def readback(image, entries):
    """Check the built image itself, not the manifest written by the build."""
    files = {}
    with image.open("rb") as disc:
        for path, lba, size, _ in iso9660.listing(disc):
            leaf = path.removeprefix("/PSP_GAME/USRDIR/")
            disc.seek(lba * 2048)
            if path == "/PSP_GAME/SYSDIR/EBOOT.BIN":
                files[extract.ELF] = disc.read(size)
            elif path == "/PSP_GAME/PARAM.SFO":
                files[extract.SFO] = disc.read(size)
            elif leaf.startswith(("ADD_DATA/FIRST.BIN", "TABLE/", "TABLE_SUB_JP/", "SCR/", "FONT/FONT.BIN")):
                files.update(arc.walk(disc.read(size), leaf))
    tags = marker.ids(entries)
    labels = {}
    count = 0
    for paths, original, slots in extract.sources():
        for copy, path in enumerate(paths):
            edits = {}
            for slot in slots:
                if slot.key not in entries:
                    if not slot.reason and slot.raw(original):
                        raise ValueError(f"missing {slot.key}")
                    continue
                jp, box = entries[slot.key]
                if slot.row(original)[1][4] != jp or slot.box != box:
                    raise ValueError(f"source drift: {slot.key}")
                label = marker.label(slot, tags[slot.key], jp, copy, original)
                edits[slot.key] = label.encode(slot.encoding)
                if copy == min(1, len(paths) - 1):
                    labels[slot.key] = label
            if not edits:
                continue
            count += len(edits)
            expected = insert.rebuild(paths[0], original, slots, edits)
            if path == extract.ELF:
                expected = insert.sign(expected)
            got = files[path]
            if not got.startswith(expected) or any(got[len(expected):]) or len(got) - len(expected) >= 32:
                raise ValueError(f"wrong marker data: {path}")
    if labels.keys() != entries.keys() or len(set(tags.values())) != len(tags):
        raise ValueError("IDs differ from translation corpus")
    print(f"{len(labels)} IDs, {count} physical text slots verified")
    font = fontbin.Font(files[marker.FONT_PATHS[0]])
    for path in marker.FONT_PATHS:
        other = fontbin.Font(files[path])
        for char in "".join(map(chr, range(32, 127))) + "％＼" + "".join(marker.PAIRS.values()):
            if not font.table[ord(char)] or font.glyph(char) != other.glyph(char):
                raise ValueError(f"missing or mismatched glyph: {char}")
    return labels, font


def measure(entries, labels, font):
    limits = {}
    proofs = set()
    for row in BOXES.read_text(encoding="utf8").splitlines()[1:]:
        group, unit, px, shot, note = row.split("\t")
        lines, _ = note.split(" ", 1)
        if group in limits or unit != "px" or min(int(px), int(lines)) < 1:
            raise ValueError(row)
        limits[group] = int(px), int(lines)
        proofs.add(build.ROOT / shot)
    for name in ("digits", "upper", "lower", "page2", "portrait"):
        proofs.add(QA / "tour/viewer" / (name + ".png"))
    used = set()
    errors = {}
    output = QA / "text.tsv"
    with output.open("w", encoding="utf8") as f:
        print("#id\tgroup\tjp\ten", file=f)
        for key, (jp, box) in entries.items():
            for n, group in enumerate(layout.groups(key, box, jp), 1):
                used.add(group)
                px, lines = limits[group]
                visible = layout.visible(labels[key], group)
                widths = [font.width(line) for line in visible.split("\n")]
                if (max(widths) > px or len(widths) > lines and group not in ("dialogue", "plain", "narration")):
                    errors.setdefault(group, f"{key} {group}: {visible!r} {widths}, limit {px} x {lines}")
                ident = key if n == 1 else f"{key}#{n}"
                print(ident, group, layout.visible(jp, group).replace("\n", r"\n"),
                      visible.replace("\n", r"\n"), sep="\t", file=f)
    if used != limits.keys():
        raise ValueError(f"unused box specifications: {limits.keys() - used}")
    if errors:
        raise ValueError(f"{len(errors)} groups overflow\n" + "\n".join(errors.values()))
    for path in proofs:
        if path.stat().st_mtime < build.OUT.stat().st_mtime:
            raise ValueError(f"proof predates marker image: {path}")
        with Image.open(path) as img:
            if img.size != (480, 272) or img.convert("L").getextrema()[1] < 100:
                raise ValueError(f"bad proof: {path}")
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "boxes.py", str(output),
                    str(BOXES)], cwd=build.ROOT, check=True)
    print(f"{len(used)} measured groups, {len(proofs)} proof screens")


if __name__ == "__main__":
    entries = marker.rows()
    labels, font = readback(build.OUT, entries)
    measure(entries, labels, font)
    with build.OUT.open("rb") as disc:
        print("Marker ISO SHA-1", hashlib.file_digest(disc, "sha1").hexdigest())
