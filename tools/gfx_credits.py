"""Group credits: the 23 staff-roll stills (tools/gfx.py pipeline, texts in gfx/credits.tsv).

The letters are removed with clean pixels of the same pattern: every still of a family has the same layout in
another colour, so a hidden pixel is read from another still (or a repeat of the pattern in the same one), its
colour mapped to this still and corrected by the local shade. The source that agrees best around the pixel wins.
"""
from concurrent.futures import ProcessPoolExecutor
from functools import cache

import numpy as np
from PIL import Image, ImageDraw

import gfx
import typeset

FONT = "KaushanScript-Regular.ttf"
ROLE_SIZE = NAME_SIZE = 16
SCALE = 4

# family -> (stills, shifts (dx, dy) under which its pattern repeats or nearly does)
FAMILIES = {
    "leaves": (range(1445, 1451), [(65, -36), (64, -36), (66, -37), (32, -18), (33, -18), (97, -54), (36, -20),
                                   (29, -16)]),
    "stars": (range(1452, 1455), [(x, 0) for x in (8, 14, 20, 32, 44, 56, 79, 96, 128)]),
    "checks": (range(1455, 1460), [(32, 0), (64, 0), (96, 0), (0, 32), (32, 32), (0, 64)]),
    "crests": (range(1460, 1464), [(153, -4), (18, -10), (88, -49), (29, -16), (50, -28), (70, -39), (8, -4)]),
    "petals": (range(1464, 1469), [(126, -46), (126, -47), (152, -20), (152, -19), (138, -33), (112, -60), (26, 26),
                                   (26, 27), (14, 14), (12, 13), (40, 40), (52, 53), (66, 67)]),
}

# still -> lines of (jp of gfx/credits.tsv, x, vertical centre of the Japanese line)
def role(jp, x, y=117):
    return ("role", jp, x, y)


def name(jp, x, y=133):
    return ("name", jp, x, y)


GAE = "株式会社グローバル・Ａ・エンタテインメント"
STILLS = {
    1445: [role("プロデューサー", 25), name("大友貴司", 30)],
    1446: [role("ゲームデザイン", 30), name("四谷三郎", 30)],
    1447: [role("ディレクター", 37), name("雲母星彦", 37)],
    1448: [role("プログラマー", 25), name("高山裕輔", 26)],
    1449: [name("高森一孝", 30)],
    1450: [role("グラフィック", 37), name("戸田項三", 37)],
    1452: [name("榎戸麻衣", 30)],
    1453: [name("青木理香", 30)],
    1454: [name("中野雅之", 30)],
    1455: [name("宮成一也", 30)],
    1456: [name("李明善", 30)],
    1457: [name("渋谷耕治", 30)],
    1458: [name("牧明宏", 30)],
    1459: [name("佐々木隆夫", 30)],
    1460: [name("松本修一", 30)],
    1461: [name("南澤正二", 30)],
    1462: [name("大河原由美", 30)],
    1463: [role("キャラクターデザイン", 37), role("パッケージアート", 37, 133), name("トキシユリコ", 37, 165)],
    1464: [role("サウンド", 25), name("株式会社ソリッドチューン", 30), name("藤原達也", 30, 149),
           name("高本誠一", 30, 165), name("三宅大輔", 30, 181)],
    1465: [role("シナリオ", 30), name("高岡明", 36)],
    1466: [role("広報", 36), name("添川和敬", 40)],
    1467: [role("パッケージ・マニュアル", 25), name("川尻さおり", 30), name("滝田麗", 30, 149)],
    1468: [role("開発", 8, 40), name(GAE, 8, 59), name("株式会社マリオネット", 8, 76),
           role("製作", 8, 120), name(GAE, 8, 139)],
}

# where the Japanese is, when not the usual block (x0, y0, x1, y1)
BOXES = {1463: (18, 104, 235, 182), 1464: (18, 104, 250, 192), 1467: (18, 104, 240, 168), 1468: (0, 28, 256, 160)}
BOX = (18, 104, 170, 146)


def texts():
    rows = (gfx.ROOT / "gfx/credits.tsv").read_text(encoding="utf8").splitlines()[1:]
    return {(kind, jp): en for kind, jp, en in (r.split("\t") for r in rows)}


ART = {}  # a worker process gets the decoded stills from its parent


@cache
def originals():
    return ART or {int(key.split("_")[0]): np.array(gfx.decode(blob)).astype(float)
            for key, (_, blob) in gfx.originals().items() if int(key.split("_")[0]) in STILLS}


def grow(mask, n):
    for _ in range(n):
        out = mask.copy()
        out[1:] |= mask[:-1]
        out[:-1] |= mask[1:]
        out[:, 1:] |= mask[:, :-1]
        out[:, :-1] |= mask[:, 1:]
        mask = out
    return mask


def lettering(a):
    """Black outlines and what they enclose, anywhere in the still."""
    hi, lo = a[..., :3].max(axis=2), a[..., :3].min(axis=2)
    mask = grow((hi < 130) & (hi - lo < 60), 3)
    mask |= ~grow(~grow(mask, 3), 3)  # closing: the white inside a letter
    return mask


def japanese(still):
    x0, y0, x1, y1 = BOXES.get(still, BOX)
    mask = np.zeros((192, 256), bool)
    mask[y0:y1, x0:x1] = grow(lettering(originals()[still]), 1)[y0:y1, x0:x1]  # with the soft rim
    return mask


@cache
def known(still):
    """Pixels that show the background pattern (the monsters and their lighter band are above row 100)."""
    ok = ~grow(lettering(originals()[still]) | japanese(still), 2)  # no rim of a donor's own letters
    if still != 1468:  # 1468 has no monsters: all of it is pattern
        ok[:100] = False
    return ok


def window(a, r):
    """Sum over the (2r+1)^2 square around each pixel."""
    pad = [(r + 1, r), (r + 1, r)] + [(0, 0)] * (a.ndim - 2)
    s = np.pad(a, pad).cumsum(axis=0).cumsum(axis=1)
    n = 2 * r + 1
    return s[n:, n:] - s[:-n, n:] - s[n:, :-n] + s[:-n, :-n]


def shifted(a, dx, dy):
    """b[y, x] = a[y + dy, x + dx], False / 0 outside."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)] = a[max(dy, 0):h - max(-dy, 0), max(dx, 0):w - max(-dx, 0)]
    return out


def background(still):
    stills, shifts = next(f for f in FAMILIES.values() if still in f[0])
    art = originals()[still][..., :3]
    mine = known(still)
    hole = japanese(still)
    best = np.full(hole.shape, np.inf)
    out = art.copy()
    shifts = [(0, 0)] + [(s * dx, s * dy) for dx, dy in shifts for s in (1, -1)]
    for other in stills:
        source = originals()[other][..., :3]
        both = mine & known(other)
        design = np.c_[source[both], np.ones(both.sum())]
        matrix = np.linalg.lstsq(design, art[both], rcond=None)[0]
        mapped = source @ matrix[:3] + matrix[3]
        for dx, dy in shifts:
            if other == still and (dx, dy) == (0, 0):
                continue
            value = shifted(mapped, dx, dy)
            valid = shifted(known(other), dx, dy)
            overlap = valid & mine
            error = np.where(overlap[..., None], art - value, 0)
            for radius, penalty in ((5, 0), (11, 2), (28, 8)):  # wider windows only where the near ones see little
                count = window(overlap.astype(float), radius)
                seen = np.maximum(count, 1)[..., None]
                shade = window(error, radius) / seen
                rest = np.where(overlap, np.abs(error - shade).mean(axis=2), 0)
                score = window(rest, radius) / seen[..., 0] + penalty
                take = hole & valid & (count >= 20) & (score < best)
                best[take] = score[take]
                out[take] = (value + shade)[take]
    left = hole & ~np.isfinite(best)
    while left.any():  # no clean copy anywhere: spread the surroundings into it
        solid = (~left).astype(float)
        count = window(solid, 1)
        fill = left & (count > 0)
        if not fill.any():
            break
        out[fill] = (window(out * solid[..., None], 1) / np.maximum(count, 1)[..., None])[fill]
        left &= ~fill
    return out.clip(0, 255).round()


@cache
def backgrounds():
    """{still: its background}, drawn in parallel: one still takes about 3.5 s, and every build needs them all."""
    with ProcessPoolExecutor(6, initializer=ART.update, initargs=(originals(),)) as pool:
        return dict(zip(STILLS, pool.map(background, STILLS)))


def rects(key):
    still = int(key.split("_")[0])
    return [(0, 28, 256, 164)] if still == 1468 else [(0, 100, 256, 92)]


def draw(key, image):
    still = int(key.split("_")[0])
    a = np.array(image.convert("RGBA"))
    hole = japanese(still)
    a[..., :3][hole] = backgrounds()[still][hole]
    layer = Image.new("RGBA", (256 * SCALE, 192 * SCALE))  # drawn large and reduced: small counters stay open
    pen = ImageDraw.Draw(layer)
    english = texts()
    for kind, jp, x, y in STILLS[still]:
        font = typeset.font(FONT, (ROLE_SIZE if kind == "role" else NAME_SIZE) * SCALE)
        pen.text((x * SCALE, (y + 5) * SCALE), english[kind, jp], font=font, anchor="ls", fill=(255, 255, 255, 255),
                 stroke_width=SCALE, stroke_fill=(0, 0, 0, 255))
    out = Image.fromarray(a)
    out.alpha_composite(layer.resize(out.size, Image.LANCZOS))
    return out
