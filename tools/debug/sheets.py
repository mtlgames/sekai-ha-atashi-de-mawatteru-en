"""Contact sheets for the visual review, from the shots of tour.py.

    python -X utf8 tools/debug/sheets.py [--root work/qa/tour] [--out work/qa/sheets] [SCENE ...]

Event scenes (events*): only the message box, twice its size, 2 columns. Other scenes: whole screens, 3 columns. Every
tile has the name of its shot above it. A shot whose picture is the same as an earlier one of the scene is left out; so
is one that drew no text, unless the scene is in PICTURES. Sheets are OUT/<scene>_<nn>.png; old ones of the scene go.
"""
import argparse
import fnmatch
import hashlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
ISO = ROOT / "build/sekai-atashi_en.iso"
CAPTION = 14
SIDE = 1980  # readers shrink pictures of more than 2000 px a side
# scenes where shots without text count too (words drawn as pictures), and which of them
PICTURES = {**{f"ending{n}": "*" for n in range(1, 5)}, "hush": "*bubble*", "paro_learns": "*win*",
            "vixen": "*turn0_*0", "tips": "*load*0"}


def top_of(rows):
    """The first line of the message box, by where its text starts."""
    y = min(rows, default=0)
    return 190 if y >= 200 else 150 if y >= 160 else 0


def tiles(folder):
    """[(shot, image)] worth looking at."""
    drawn = {}
    for line in (folder / "text.tsv").read_text(encoding="utf-8").splitlines():
        shot, _, y, *_ = line.split("\t")
        drawn.setdefault(shot, []).append(float(y))
    seen = set()
    for file in sorted(folder.glob("[0-9]*.png")):
        if file.stem not in drawn and not fnmatch.fnmatch(file.stem, PICTURES.get(folder.name, "")):
            continue
        image = Image.open(file).convert("RGB")
        if folder.name.startswith("events"):
            image = image.crop((0, top_of(drawn.get(file.stem, [])), image.width, image.height))
            image = image.resize((image.width * 2, image.height * 2), Image.NEAREST)
        digest = hashlib.sha1(image.tobytes()).digest()
        if digest not in seen:
            seen.add(digest)
            yield file.stem, image


def sheet(group):
    width, height = group[0][1].size
    cols = SIDE // width if width > 480 else 3
    page = Image.new("RGB", (cols * width, -(-len(group) // cols) * (height + CAPTION)), (64, 0, 64))
    draw = ImageDraw.Draw(page)
    for n, (name, image) in enumerate(group):
        x, y = n % cols * width, n // cols * (height + CAPTION)
        draw.text((x + 4, y + 1), name, (255, 255, 0))
        page.paste(image, (x, y + CAPTION))
    return page


def scene(folder, out):
    for old in out.glob(f"{folder.name}_[0-9][0-9].png"):
        old.unlink()
    groups = {}
    for name, image in tiles(folder):
        groups.setdefault(image.size, []).append((name, image))
    count = 0
    for (width, height), group in groups.items():
        size = (SIDE // width if width > 480 else 3) * min(SIDE // (height + CAPTION), 99 if width > 480 else 4)
        for at in range(0, len(group), size):
            sheet(group[at:at + size]).save(out / f"{folder.name}_{count:02d}.png")
            count += 1
    return count


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--root", type=Path, default=ROOT / "work/qa/tour")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/sheets")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    folders = [args.root / s for s in args.scenes] or sorted(p.parent for p in args.root.glob("*/text.tsv"))
    total = 0
    for folder in folders:
        count = scene(folder, args.out)
        total += count
        print(f"{folder.name}: {count} sheets")
    print(f"{total} sheets in {args.out}")
    if not args.scenes and args.root.resolve() == ROOT / "work/qa/tour":
        import tour_scenes
        built, old = ISO.stat().st_mtime, []
        for name in tour_scenes.SCENES:
            done = args.root / name / "done"
            if name not in tour_scenes.SCRATCH and (not done.exists() or done.stat().st_mtime < built):
                old.append(name)
        if old:
            print("not shot on this build: " + ", ".join(old))
            return 1
        # phase8_check.py: these scenes ran on this image (a rebuild gives the same bytes with a new date)
        (args.root / "build.sha1").write_text(hashlib.sha1(ISO.read_bytes()).hexdigest() + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
