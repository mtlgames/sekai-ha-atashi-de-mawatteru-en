"""Labelled contact sheets of every unique GIM, grouped by disc folder -> work/sheets/<group>_NN.png.

Needs `python tools/skill.py gim.py scan work/unpacked --out work/gim` first.
"""
import pathlib
import sys

from PIL import Image, ImageDraw

from skill import SKILL

sys.path.append(str(pathlib.Path(SKILL) / "scripts"))
import gim  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
GIMS = ROOT / "work/gim"
OUT = ROOT / "work/sheets"
W, H = 1600, 1200


def unique():
    """[(key, group, source)] of every unique GIM."""
    rows = (GIMS / "index.tsv").read_text(encoding="utf-8").splitlines()[1:]
    for r in rows:
        key, source, _, _, _, copy_of = r.split("\t")
        if key != copy_of:
            continue
        rel = source.replace("\\", "/").split("unpacked/")[1]
        group = rel.split("/")[0]
        if ".gmo" in rel.lower():
            group = "model"
        yield key, group, rel


def render(key):
    data = (GIMS / f"{key}.gim").read_bytes()
    img = gim.parse(data)[0]
    w, h, rows = gim.to_rgba(data, img)
    out = Image.frombytes("RGBA", (w, h), b"".join(rows))
    bg = Image.new("RGBA", out.size, (72, 40, 104, 255))
    bg.alpha_composite(out)
    return bg


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    groups = {}
    for key, group, _ in unique():
        groups.setdefault(group, []).append(key)
    for group, keys in sorted(groups.items()):
        sheet, x, y, rowh, n = Image.new("RGBA", (W, H), "black"), 0, 0, 0, 0
        draw = ImageDraw.Draw(sheet)
        for key in keys:
            try:
                im = render(key)
            except Exception as e:  # reported, so the survey knows what it did not see
                print("skip", key, type(e).__name__, e)
                continue
            cw, ch = max(im.width, 70) + 4, im.height + 16
            if x + cw > W:
                x, y, rowh = 0, y + rowh, 0
            if y + ch > H:
                sheet.save(OUT / f"{group}_{n:02}.png")
                sheet, x, y, rowh, n = Image.new("RGBA", (W, H), "black"), 0, 0, 0, n + 1
                draw = ImageDraw.Draw(sheet)
            draw.text((x, y), key, fill="yellow")
            sheet.paste(im, (x, y + 12))
            x, rowh = x + cw, max(rowh, ch)
        sheet.crop((0, 0, W, max(y + rowh, 1))).save(OUT / f"{group}_{n:02}.png")
        print(group, len(keys), "gims", n + 1, "sheets")


if __name__ == "__main__":
    main()
