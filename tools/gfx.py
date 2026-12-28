"""Text drawn as graphics: redraw it in English, at build time, from the images in the dump.

    python -X utf8 tools/gfx.py preview GROUP    work/gfx/out/GROUP/<key>.jp.png and .en.png, as the game will show them
    python -X utf8 tools/gfx.py check            every image of gfx/images.tsv is redrawn, changes stay in the group's rects

gfx/images.tsv lists the images (key as in docs/re/graphics.md, group, md5 of the original GIM, copies on the disc).
tools/gfx_GROUP.py draws a group: `draw(key, image) -> image` (Pillow RGBA, same size) and `rects(key) -> [(x, y, w, h)]`,
the areas it may change. An indexed image keeps its palette: a changed pixel takes the nearest palette colour, all
others keep their index. No original art is stored in the repo.
"""
import hashlib
import importlib
import io
import struct
import sys
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image

import gim

ROOT = Path(__file__).resolve().parents[1]
MAGIC = b"MIG.00.1PSP"
OUT = ROOT / "work/gfx/out"


@cache
def images():
    """{md5: (key, group, copies)}"""
    rows = (ROOT / "gfx/images.tsv").read_text(encoding="utf8").splitlines()[1:]
    return {md5: (key, group, int(copies)) for key, group, md5, copies in (r.split("\t") for r in rows)}


def module(group):
    return importlib.import_module(f"gfx_{group}")


def decode(data):
    img = gim.parse(data)[0]
    w, h, rows = gim.to_rgba(data, img)
    return Image.frombytes("RGBA", (w, h), b"".join(rows))


def encode(data, new):
    """The GIM with the changed pixels of `new`; same size, same palette."""
    img = gim.parse(data)[0]
    if img.fmt not in (4, 5):
        raise ValueError(f"format {img.fmt} is not indexed")
    old = np.array(decode(data)).astype(int)
    new = np.array(new.convert("RGBA")).astype(int)
    if old.shape != new.shape:
        raise ValueError(f"size changed: {old.shape} -> {new.shape}")
    pal = np.array(gim.palette(data, img)).astype(int)
    changed = (old != new).any(axis=2) & ((old[..., 3] > 0) | (new[..., 3] > 0))
    colours, back = np.unique(new[changed], axis=0, return_inverse=True)
    weight = (colours[:, None, 3] + pal[None, :, 3]) / 510  # invisible pixels only need the right alpha
    distance = weight * ((colours[:, None, :3] - pal[None, :, :3]) ** 2).sum(axis=2)
    distance += 3 * (colours[:, None, 3] - pal[None, :, 3]) ** 2
    nearest = distance.argmin(axis=1)[back.reshape(-1)]

    pitch = (img.w * img.bpp // 8 + 15) // 16 * 16
    height = (img.h + 7) // 8 * 8 if img.swz else img.h
    raw = data[img.pix:img.pix + pitch * height]
    lines = np.frombuffer(gim.unswizzle(raw, pitch, height) if img.swz else raw, np.uint8).reshape(height, pitch).copy()
    if img.fmt == 5:
        lines[:img.h, :img.w][changed] = nearest
    else:
        cells = np.stack([lines & 15, lines >> 4], axis=2).reshape(height, pitch * 2)
        cells[:img.h, :img.w][changed] = nearest
        lines = cells[:, ::2] | cells[:, 1::2] << 4
    raw = lines.astype(np.uint8).tobytes()
    out = bytearray(data)
    out[img.pix:img.pix + len(raw)] = gim.swizzle(raw, pitch, height) if img.swz else raw
    return bytes(out)


@cache
def redrawn(md5, data):
    key, group, _ = images()[md5]
    return encode(data, module(group).draw(key, decode(data)))


def find(data):
    """[(offset, md5, bytes)] of the listed images inside a file."""
    out, at = [], data.find(MAGIC)
    while at >= 0:
        blob = data[at:at + 16 + struct.unpack_from("<I", data, at + 0x14)[0]]
        md5 = hashlib.md5(blob).hexdigest()
        if md5 in images():
            out.append((at, md5, blob))
        at = data.find(MAGIC, at + 1)
    return out


class Redraw:
    """Applied to every file of the disc; finish() fails when a copy was not met."""

    def __init__(self):
        self.seen = {}

    def __call__(self, data):
        for at, md5, blob in find(data):
            self.seen[md5] = self.seen.get(md5, 0) + 1
            data = data[:at] + redrawn(md5, blob) + data[at + len(blob):]
        return data

    def finish(self):
        lost = {key: (self.seen.get(md5, 0), copies) for md5, (key, _, copies) in images().items()
                if self.seen.get(md5, 0) != copies}
        if lost:
            raise ValueError(f"copies redrawn, expected: {lost}")


def originals():
    """{key: (md5, GIM bytes)} from the dump."""
    import build
    out = {}

    def collect(path, data):
        for _, md5, blob in find(data):
            out[images()[md5][0]] = md5, blob
        return data

    build.replacements(collect)
    return out


def picture(name="PIC0.PNG"):
    """The description picture of the XMB, redrawn (PNG bytes)."""
    import build
    import iso9660
    with build.ROM.open("rb") as disc:
        lba, size = next((lba, size) for path, lba, size, _ in iso9660.listing(disc) if path == f"/PSP_GAME/{name}")
        disc.seek(lba * 2048)
        old = Image.open(io.BytesIO(disc.read(size)))
    new = module("ui").draw("PIC0", old.convert("RGBA"))
    buf = io.BytesIO()
    new.save(buf, "PNG", optimize=True)
    return old.convert("RGBA"), new, buf.getvalue()


def outside(group, key, old, new):
    """Pixels changed outside the group's rects."""
    a, b = np.array(old).astype(int), np.array(new).astype(int)
    diff = (a != b).any(axis=2) & ((a[..., 3] > 0) | (b[..., 3] > 0))
    if not diff.any():
        return "nothing redrawn"
    for x, y, w, h in module(group).rects(key):
        diff[y:y + h, x:x + w] = False
    return f"{int(diff.sum())} pixels changed outside the rects" if diff.any() else ""


def results(group=None):
    """(group, key, original, redrawn as the game shows it)"""
    sources = originals()
    for md5, (key, name, _) in images().items():
        if group in (None, name):
            yield name, key, decode(sources[key][1]), decode(redrawn(*sources[key]))
    if group in (None, "ui"):
        old, new, _ = picture()
        yield "ui", "PIC0", old, new


def main(argv):
    if argv[:1] == ["preview"] and len(argv) == 2:
        folder = OUT / argv[1]
        folder.mkdir(parents=True, exist_ok=True)
        for group, key, old, new in results(argv[1]):
            old.save(folder / f"{key}.jp.png")
            new.save(folder / f"{key}.en.png")
            print(key, outside(group, key, old, new) or "ok")
        return 0
    if argv == ["check"]:
        bad = [f"{key}: {p}" for group, key, old, new in results() if (p := outside(group, key, old, new))]
        print("\n".join(bad) or f"{len(images()) + 1} images redrawn")
        return 1 if bad else 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
