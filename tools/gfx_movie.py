"""gfx_movie.py: the ending movie (MOVIE/ED.PMF) with its credits in English. Texts: gfx/movie.tsv.

    movie() -> bytes                        the finished ED.PMF; cached in work/gfx/out/movie/ by a hash of its inputs
    python -X utf8 tools/gfx_movie.py       build it from the dump (minutes the first time) -> work/gfx/out/movie/ED.PMF
    python -X utf8 tools/gfx_movie.py table                 where every caption was and where the English one is
    python -X utf8 tools/gfx_movie.py sheet OUT.png F ...   frames F (or A-B/STEP), original left, English right

The credits lie on a strip that scrolls at a constant speed over the artwork; `offset` gives the strip position of the
left screen edge in a frame. The original is 30 fps with two frames dropped, so the strip jumps there.

Background under the letters (`clean`), only in pixels that the scrolling letters cover:
1. `low_rank`: in a window of time and columns every pixel is a mix of a few time courses (still pictures and
   cross-fades). The courses come from the rows above the captions, each pixel's share from the frames that show it.
2. `Scenes`: where pictures move or a wipe runs, the frame is composed again from its plates (the four background
   patterns) and layers (characters), with position and opacity fitted to the visible pixels. The artwork is
   interlaced, so even and odd lines are fitted apart; the captions are not.
The last line stands still over a still background, which is seen before it fades in."""
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")      # the thread pools below do the sharing
import csv
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import iso9660
import pmf

DISC = "/PSP_GAME/USRDIR/MOVIE/ED.PMF"
TABLE = ROOT / "gfx/movie.tsv"
CREDITS = ROOT / "gfx/credits.tsv"
FONT = ROOT / "fonts/LilitaOne-Regular.ttf"
OUT = ROOT / "work/gfx/out/movie"
JOBS = 6
W, H = 480, 272

# ---------------------------------------------------------------- the strip

SPEED, ORIGIN, DROPS = 3.6296370, -343.951, (999, 1998)
FIRST, LAST = 92, 2250                  # frames with scrolling captions
Y0 = 206                                # first caption row; the rows above are never covered
TOP = 110                               # first row that is used to follow the artwork


def offset(i):
    i = np.asarray(i)
    return SPEED * (i + sum((i >= d).astype(int) for d in DROPS)) + ORIGIN


def strip_mask(frames):
    """The Japanese lettering on the strip (bool, rows from Y0): red in the average of all frames, holes filled."""
    width = int(offset(LAST)) + W + 8
    acc, n = np.zeros((H - Y0, width), np.float32), np.zeros(width, np.float32)
    for i in range(FIRST, LAST):
        a = frames[i, Y0:].astype(np.int16)
        red = (np.clip(a[..., 0] - np.maximum(a[..., 1], a[..., 2]) - 60, 0, 100) / 100).astype(np.float32)
        x = np.arange(W) + offset(i)
        k = np.floor(x).astype(int)
        t = (x - k).astype(np.float32)
        for q, w in ((k, 1 - t), (k + 1, t)):
            ok = q >= 0
            acc[:, q[ok]] += (red * w)[:, ok]
            n[q[ok]] += w[ok]
    s = acc / np.maximum(n, 1)
    s[:, n < 20] = 0
    return filled(s > 0.3)


def filled(mask):
    """A mask with the holes that do not reach the picture's edge."""
    im = Image.fromarray(np.uint8(np.pad(mask, 1)) * 255).copy()    # the copy can be written to
    ImageDraw.floodfill(im, (0, 0), 128)
    return np.asarray(im)[1:-1, 1:-1] != 128


def grown(mask, r):
    return np.asarray(Image.fromarray(np.uint8(np.pad(mask, r)) * 255).filter(ImageFilter.MaxFilter(2 * r + 1)))[r:-r, r:-r] > 0


def frame_masks(letters, count, grow=3):
    """Per frame, the pixels (rows from Y0) that the scrolling lettering and its soft edge cover."""
    m = grown(letters, grow)
    out = np.zeros((count, H - Y0, W), bool)
    for i in range(FIRST, LAST):
        for d in (0, 1):
            x = np.arange(W) + int(np.floor(offset(i))) + d
            ok = (x >= 0) & (x < m.shape[1])
            out[i][:, ok] |= m[:, x[ok]]
    return out


# ---------------------------------------------------------------- still pictures and cross-fades

NOISE = 12            # larger: calmer guesses for pixels that are seldom visible


def patch(frames, masks, t0, t1, x0, x1, rank=14):
    """Caption rows of a window of time and columns, rebuilt from few time courses."""
    n = t1 - t0
    up = frames[t0:t1, TOP:Y0, x0:x1].reshape(n, -1).astype(np.float32)
    lo = frames[t0:t1, Y0:, x0:x1].astype(np.float32).reshape(n, -1, 3)
    seen = (~masks[t0:t1, :, x0:x1]).reshape(n, -1).astype(np.float32)
    lo *= seen[..., None]
    w, u = np.linalg.eigh(up @ up.T / up.shape[1])
    w, u = w[::-1][:rank] / n, u[:, ::-1][:, :rank]
    keep = w > 0.15
    keep[0] = True
    w, u = w[keep], u[:, keep] * np.sqrt(n)
    r, p = u.shape[1], lo.shape[1]
    for last in (False, False, True):
        uu = (u[:, :, None] * u[:, None, :]).reshape(n, -1)
        a = (uu.T @ seen).T.reshape(p, r, r) + np.diag(NOISE / np.maximum(w, 1e-3)).astype(np.float32)
        v = np.linalg.solve(a, np.einsum("tk,tpc->pkc", u, lo, optimize=True))
        if last:
            return np.einsum("tk,pkc->tpc", u, v, optimize=True).reshape(n, H - Y0, x1 - x0, 3)
        vu = up.T @ u / n                       # the courses again, now with the caption rows
        vv = np.einsum("pkc,plc->pkl", v, v, optimize=True).reshape(p, -1)
        b = np.einsum("tpc,pkc->tk", lo, v, optimize=True) + up @ vu
        u = np.linalg.solve((seen @ vv).reshape(n, r, r) + vu.T @ vu, b[..., None])[..., 0]
        w = np.maximum((vu ** 2).mean(0), 1e-3)


def low_rank(frames, masks, span=112, wide=48):
    """Rows from Y0 of the frames FIRST..LAST, every pixel estimated (overlapping windows, blended)."""
    out = np.zeros((LAST - FIRST, H - Y0, W, 3), np.uint8)
    tent = lambda k: np.minimum(np.arange(1, k + 1), np.arange(k, 0, -1)).astype(np.float32)
    starts = [min(t, LAST - span) for t in range(FIRST, LAST - span // 2, span // 2)]
    acc, wt = np.zeros((span, H - Y0, W, 3), np.float32), np.zeros((span, 1, W, 1), np.float32)

    def one(job):
        t, x = job
        x0, x1 = max(x, 0), min(x + wide, W)
        if not masks[t:t + span, :, x0:x1].any():
            return None
        return x0, x1, tent(wide)[x0 - x:x1 - x], patch(frames, masks, t, t + span, x0, x1)

    with ThreadPoolExecutor(JOBS) as pool:
        for t, after in zip(starts, starts[1:] + [LAST]):
            for r in pool.map(one, [(t, x) for x in range(-wide // 2, W, wide // 2)]):
                if r:
                    x0, x1, xw, est = r
                    w = tent(span)[:, None, None, None] * xw[None, None, :, None]
                    acc[:, :, x0:x1] += w * est
                    wt[:, :, x0:x1] += w
            k = after - t                       # these frames are finished: later windows start after them
            out[t - FIRST:after - FIRST] = np.clip(np.round(acc[:k] / np.maximum(wt[:k], 1e-6)), 0, 255)
            for a in (acc, wt):
                a[:span - k] = a[k:].copy()
                a[span - k:] = 0
    return out


# ---------------------------------------------------------------- moving pictures and wipes

def rows():
    return np.arange(TOP, H)[:, None]


def wipe_bands(t):
    """Green to blue: seven bands that open from the left and the right by turns."""
    x, odd = np.arange(W)[None], rows() % 2
    edge = 16 * (t - 475.5) - 8 * odd
    band = np.searchsorted((38, 76, 116, 154, 194, 232), rows(), side="right")
    return np.where(band % 2 == 1, x < edge, x >= W - edge)


def wipe_cross(t):
    """Blue to checks: a growing cross."""
    x, odd = np.arange(W)[None], rows() % 2
    return (np.abs(rows() + 0.5 - 137) < 12.5 + 4 * (t - 930) - 2 * odd) | (np.abs(x + 0.5 - 240) < 7 * (t - 926.43) - 3.5 * odd)


def wipe_tiles(t):
    """Checks to stripes: twelve growing rectangles."""
    k = np.maximum(t - 1566 - 0.5 * (rows() % 2), 0)
    x = np.abs((np.arange(W)[None] + 0.5) % 120 - 60)
    y = np.min([np.abs(rows() + 0.5 - c) for c in (44, 134, 227)], 0)
    return (x < 1.9 * k) & (y < 1.38 * k)


# name: (background it stands on, frames where it is whole, columns, moves in those frames)
LAYERS = {
    "nero": ("G", (441, 470), (30, 250), ""), "vixen": ("G", (441, 470), (320, 480), ""),
    "boy1": ("B", (513, 558), (60, 235), ""), "boy2": ("B", (513, 558), (290, 480), ""),
    "sketch1": ("B", (691, 729), (30, 245), "x"), "sketch2": ("B", (691, 729), (245, 470), "x"),
    "plaid1": ("B", (752, 789), (40, 245), ""), "plaid2": ("B", (752, 789), (245, 450), ""),
    "sketch3": ("B", (813, 850), (150, 330), "x"), "plaid3": ("B", (883, 920), (140, 330), ""),
    "slime1": ("C", (959, 967), (30, 190), ""), "slime2": ("C", (959, 967), (280, 480), ""),
    "hero": ("C", (1046, 1069), (150, 300), ""), "spoon": ("C", (1262, 1289), (195, 275), ""),
    "coat": ("C", (1206, 1288), (0, 175), ""),
    "girl": ("C", (1125, 1143), (171, 320), ""), "lady": ("C", (1205, 1288), (270, 480), ""),
    "queen": ("C", (1535, 1564), (140, 370), ""), "sketch4": ("D", (1599, 1627), (190, 330), ""),
}
# frames, background before and after, wipe, layers from bottom to top with what changes: o(pacity), x, y, l(ean),
# and where x starts
SEGMENTS = (
    (472, 512, "GB", wipe_bands, (("nero", "o"), ("vixen", "o"), ("boy1", "o"), ("boy2", "o"))),
    (671, 752, "B", None, (("sketch1", "ox"), ("sketch2", "ox"), ("plaid1", "o"), ("plaid2", "o"))),
    (789, 813, "B", None, (("plaid1", "ox"), ("plaid2", "ox"), ("sketch3", "ox"))),
    (813, 883, "B", None, (("sketch3", "ox"), ("plaid3", "o"))),
    (921, 967, "BC", wipe_cross, (("plaid3", "o"), ("slime1", "o"), ("slime2", "o"))),
    (967, 1008, "C", None, (("slime1", "oxy"), ("slime2", "oxy"))),
    (1008, 1070, "C", None, (("hero", "o"),)),
    (1070, 1103, "C", None, (("hero", "o"), ("coat", "o", 150))),
    (1103, 1144, "C", None, (("coat", "x", 150), ("girl", "o"))),
    (1144, 1183, "C", None, (("coat", ""), ("girl", "o"), ("lady", "ox", -150))),
    (1183, 1205, "C", None, (("coat", ""), ("lady", "x", -150))),
    (1205, 1289, "C", None, (("coat", ""), ("spoon", "oy"), ("lady", ""))),
    (1289, 1304, "C", None, (("coat", ""), ("spoon", "xyl"), ("lady", ""))),
    (1565, 1599, "CD", wipe_tiles, (("queen", "o"), ("sketch4", "o"))),
)


class Scenes:
    def __init__(self, frames, masks):
        self.frames, self.masks = frames, masks
        self.plates = self.all_plates()
        # no threads here or in the segments: with arrays this small they only wait for each other
        self.layers = {name: self.layer(*v) for name, v in LAYERS.items()}

    def frame(self, i):
        """Rows from TOP of a frame, covered pixels NaN."""
        a = self.frames[i, TOP:].astype(np.float32)
        a[Y0 - TOP:][self.masks[i]] = np.nan
        return a

    def hold(self, *spans, most=30):
        """The still picture of these frames; NaN where the captions always cover it."""
        t = [i for a, b in spans for i in range(a, b)]
        t = t[::max(1, len(t) // most)]
        return nanmedian(np.stack([self.frame(i) for i in t]))

    def all_plates(self):
        beside, between = self.hold((838, 850), (883, 920)), self.hold((585, 650))
        blue = self.hold((669, 672))                                # nobody is there for a moment
        blue[:, 180:300] = between[:, 180:300]                      # else two stand at the sides, or one in the
        blue[:, :150], blue[:, 335:] = beside[:, :150], beside[:, 335:]     # middle
        blue = np.where(np.isnan(blue), nanmedian(np.stack([beside, between, self.hold((752, 789))])), blue)
        checks = self.hold((1008, 1028))
        checks[:Y0 - TOP, 185:295] = np.nan                         # a slime sits there
        for k in (32, -32, 64, -64, 96, -96, 128, -128):            # the pattern repeats
            checks = np.where(np.isnan(checks), shifted(checks, k, 0), checks)
        stripes = self.hold((2146, 2222))
        left = self.hold((1692, 1725))
        stripes[:, :178] = left[:, :178]
        stripes[Y0 - TOP:, 178:212] = left[Y0 - TOP:, 178:212]
        stripes[:Y0 - TOP, 150:210] = np.nan
        return {"G": self.hold((86, 93)), "B": blue, "C": checks, "D": stripes}

    def layer(self, ground, span, box, moves):
        """Picture and opacity (0 or 1), rows from TOP, as in the first frame of its span."""
        x0, x1 = box
        plate = self.plates[ground]
        if not moves:
            pic = self.hold(span)
        else:
            pic = self.hold((span[0], span[0] + 2))                 # the visible rows are enough to follow it
            whole = self.cut(pic, plate, x0, x1)
            shots, at = [], [[0.0, 1.0, 0.0, 0.0]]
            for i in range(*span):
                at, _ = self.fit(self.frame(i), plate, [(pic, whole)], ["x"], at)
                shots.append(shifted(self.frame(i), -at[0][0], 0))
            seen = nanmedian(np.stack(shots))
            pic = np.where(np.isnan(seen), pic, seen)
        for x in range(x0, x1):         # what the captions always cover: from the nearest rows above and below, where
            hole = np.isnan(pic[:, x, 0])                           # the character is on both sides of the gap
            if hole.any() and not hole.all():
                known = np.where(~hole)[0]
                there = np.abs(pic[known, x] - plate[known, x]).max(1) > 14
                y = np.where(hole)[0]
                above, below = np.clip(np.searchsorted(known, y) - 1, 0, None), np.searchsorted(known, y)
                both = there[above] & there[np.minimum(below, len(known) - 1)]
                mixed = np.stack([np.interp(y, known, pic[known, x, c]) for c in range(3)], 1)
                pic[y, x] = np.where(both[:, None], mixed, plate[y, x])
        return pic, self.cut(pic, plate, x0, x1)

    @staticmethod
    def cut(pic, plate, x0, x1):
        on = np.nan_to_num(np.abs(pic - plate).max(2), nan=0.0) > 14
        on[:, :x0] = on[:, x1:] = False
        im = Image.fromarray(np.uint8(np.pad(on, 4)) * 255)
        for f in (ImageFilter.MaxFilter(3), ImageFilter.MinFilter(3), ImageFilter.MinFilter(3), ImageFilter.MaxFilter(3)):
            im = im.filter(f)
        return filled(np.asarray(im)[4:-4, 4:-4] > 0).astype(np.float32)

    @staticmethod
    def compose(ground, layers, state):
        out = ground.copy()
        for (pic, on), (x, o, y, lean) in zip(layers, state):
            cols = np.where(on.any(0))[0]
            if o <= 0 or not len(cols):
                continue
            wide = int(abs(lean) * 110) + 1
            x0 = max(int(cols[0] + min(x, 0)) - wide, 0)
            x1 = min(int(cols[-1] + max(x, 0)) + 2 + wide, on.shape[1])
            a, part = on[:, x0:x1, None], out[:, x0:x1]
            p = np.nan_to_num(pic[:, x0:x1]) * a                    # premultiplied: edges stay clean when it moves
            if x or y:
                a, p = shifted(a, x, y, 0.0), shifted(p, x, y, 0.0)
            if lean:                    # rows slide against each other: near enough to a small turn
                r = np.arange(len(a))[:, None]
                at = np.clip(np.arange(x1 - x0)[None] - np.round(lean * (r - 100)).astype(int), 0, x1 - x0 - 1)
                a, p = a[r, at], p[r, at]
            part[:] = np.where(a > 0, part * (1 - o * a) + p * o, part)
        return out

    def fit(self, frame, ground, layers, moves, state, parity=None):
        """The state [x, opacity, y, lean] of every layer that comes closest to the visible pixels of a frame."""
        lines = slice(None, None, 3) if parity is None else slice(parity, None, 6)  # a sample of the lines is enough
        cols = np.where(np.any([on.any(0) for _, on in layers], 0))[0]
        reach = [s[0] for s in state] + [0]     # the layers' columns, where they stand and where they stood
        x0 = max(int(cols[0] + min(reach)) - 12, 0)
        x1 = min(int(cols[-1] + max(reach)) + 13, W)
        part = (slice(None) if any(k in m for m in moves for k in "yl") else lines, slice(x0, x1))
        ground, layers = ground[part], [(pic[part], on[part]) for pic, on in layers]
        inner = lines if part[0] == slice(None) else slice(None)    # compose all lines only for a move up or down
        want = frame[part][inner]
        seen = ~(np.isnan(want) | np.isnan(ground[inner])).any(2)
        want = want[seen]

        def cost(s):
            d = np.abs(self.compose(ground, layers, s)[inner][seen] - want)
            return float(np.minimum(d, 60).mean())

        state = [list(map(float, s)) for s in state]
        best = cost(state)
        step = {"x": 4.0, "o": 0.2, "y": 2.0, "l": 0.08}
        for _ in range(60):
            moved = False
            for k, what in enumerate(moves):
                for key in what:
                    j = "xoyl".index(key)
                    for d in (-step[key], step[key]):
                        s = [list(q) for q in state]
                        s[k][j] = min(max(s[k][j] + d, 0.0), 1.0) if key == "o" else s[k][j] + d
                        c = cost(s)
                        if c < best - 1e-3:
                            best, state, moved = c, s, True
                            break
            if not moved:
                step = {k: v / 2 for k, v in step.items()}
                if step["x"] < 0.1:
                    break
        return state, best

    def segment(self, seg):
        """{frame: rows from Y0} of a segment, and the mean error on the pixels that are visible."""
        a, b, grounds, wipe, parts = seg
        layers = [self.layers[p[0]] for p in parts]
        moves = [p[1] for p in parts]
        out, errors = {}, []
        state = None
        for i in range(a, b):
            frame = self.frame(i)
            ground = self.plates[grounds[0]]
            if wipe:
                ground = np.where(wipe(i)[..., None], self.plates[grounds[1]], ground)
            if state is None:
                half = [[float(sum(p[2:])), 0.5 if "o" in p[1] else 1.0, 0.0, 0.0] for p in parts]
                state = [half, half]
            pic = np.empty_like(frame)
            for parity in (0, 1):
                state[parity], e = self.fit(frame, ground, layers, moves, state[parity], parity)
                pic[parity::2] = self.compose(ground, layers, state[parity])[parity::2]
                errors.append(e)
            out[i] = pic[Y0 - TOP:]
        return out, errors


def nanmedian(a):
    """np.nanmedian over the first axis, quiet and quick."""
    n = (~np.isnan(a)).sum(0)
    s = np.sort(a, 0)                               # NaN sorts last
    lo = np.take_along_axis(s, np.maximum((n - 1) // 2, 0)[None], 0)[0]
    hi = np.take_along_axis(s, np.maximum(n // 2, 0)[None].clip(0, len(a) - 1), 0)[0]
    return np.where(n > 0, (lo + hi) / 2, np.nan).astype(np.float32)


def shifted(a, dx, dy, blank=np.nan):
    """The picture moved right by dx and down by dy (bilinear), `blank` where nothing is known."""
    for axis, d in ((1, dx), (0, dy)):
        if not d:
            continue
        k = int(np.floor(d))
        t = d - k
        out = None
        for q, w in ((k, 1 - t), (k + 1, t)):
            if not w:
                continue
            b = np.full_like(a, blank)
            n = a.shape[axis]
            if abs(q) < n:
                src, dst = [slice(None)] * a.ndim, [slice(None)] * a.ndim
                src[axis], dst[axis] = slice(max(-q, 0), n - max(q, 0)), slice(max(q, 0), n - max(-q, 0))
                b[tuple(dst)] = a[tuple(src)]
            out = b * w if out is None else out + b * w
        a = out
    return a


def clean(frames, report=False):
    """Rows from Y0 of the frames FIRST..LAST without the scrolling credits."""
    masks = frame_masks(strip_mask(frames), len(frames))
    est = low_rank(frames, masks)
    scenes = Scenes(frames, masks)
    for seg in SEGMENTS:
        pics, errors = scenes.segment(seg)
        if report:
            print(f"frames {seg[0]}-{seg[1]}: background fits to {np.mean(errors):.1f} of 255, worst {max(errors):.1f}", flush=True)
        for i, p in pics.items():
            est[i - FIRST] = np.clip(np.round(np.where(np.isnan(p), est[i - FIRST], p)), 0, 255)
    seen = ~masks[FIRST:LAST]
    est[seen] = frames[FIRST:LAST, Y0:][seen]
    return est


# ---------------------------------------------------------------- the English

WHITE, RED = (255, 235, 221), (251, 50, 55)
SIZE, STROKE, TRACK = 16, 2.4, 0.5      # screen pixels
NARROW = 0.9                            # English is wider than Japanese: condensed to stay near the original times
ROLE, NAME = 230.4, 256.8               # baselines
INDENT, GAP = 12, 20                    # of a name under its role; between two captions
BOUNDS = (455, 7850)                    # the strip between the first Japanese caption and the end of the scroll
FINE = 8                                # drawn this many times larger, so a caption can stand between two pixels
END = 2263                              # the last caption may leave a little later than the Japanese one
STILL_IN, STILL_OUT = (2224, 2324), (2324, 2341)
STILL_BOX = (222, 112, 462, 160)
STILL_AT = (340.5, 141.3)               # middle and baseline of the still line


def texts():
    with TABLE.open(encoding="utf-8", newline="") as f:
        out = [{k: v or "" for k, v in r.items()} for r in csv.DictReader(f, delimiter="\t")]
    with CREDITS.open(encoding="utf-8", newline="") as f:
        known = {(r["key"], r["jp"]): r["en"] for r in csv.DictReader(f, delimiter="\t")}
    for r in out:                       # the stills and the movie must agree
        for kind, jp, en in (("role", r["role"], r["role_en"]), ("name", r["name"], r["name_en"])):
            if known.get((kind, jp), en) != en:
                raise ValueError(f"{jp}: {en!r} here, {known[kind, jp]!r} in {CREDITS.name}")
    return out


def star(d, x, y, r, fill):
    a = np.radians(np.arange(10) * 36 - 90)
    k = np.where(np.arange(10) % 2, 0.5, 1.0) * r
    d.polygon([(float(x + p), float(y + q)) for p, q in zip(k * np.cos(a), k * np.sin(a))], fill=fill)


def lettering(text, scale=1.0):
    """(premultiplied RGBA, FINE times enlarged, float 0-1; x of the text's start; y of its baseline)."""
    size = SIZE * FINE * scale
    font = ImageFont.truetype(str(FONT), size)
    pad, edge = int(6 * FINE * scale), STROKE * FINE * scale
    xs, x = [], float(pad)
    for a, b in zip(text, text[1:] + " "):
        xs.append(x)
        wide = size * 0.86 if a == "☆" else font.getlength(a + b) - font.getlength(b)
        x += wide + TRACK * FINE * scale
    base = int(size * 1.1) + pad
    face = Image.new("L", (int(x) + pad, base + int(size * 0.4) + pad), 0)
    back = Image.new("L", face.size, 0)
    for c, x in zip(text, xs):
        if c == "☆":                    # the font has no star: an open one, as in the original
            mx, my, r = x + size * 0.43, base - size * 0.33, size * 0.46
            star(ImageDraw.Draw(back), mx, my, r + edge * 1.7, 255)
            star(ImageDraw.Draw(face), mx, my, r, 255)
            star(ImageDraw.Draw(face), mx, my, r * 0.5, 0)
        else:
            if font.getmask(c).getbbox() is None and c != " ":
                raise ValueError(f"{c!r} is not in {FONT.name}")
            ImageDraw.Draw(back).text((x, base), c, font=font, fill=255, anchor="ls", stroke_width=edge, stroke_fill=255)
            ImageDraw.Draw(face).text((x, base), c, font=font, fill=255, anchor="ls")
    thin = int(face.width * NARROW), face.height
    f, b = (np.asarray(m.resize(thin, Image.LANCZOS), np.float32)[..., None] / 255 for m in (face, back))
    b = np.maximum(f, b)
    return np.concatenate([np.array(WHITE) * f + np.array(RED) * (b - f), b], 2).astype(np.float32), int(pad * NARROW), base


def text_width(text):
    fine, pad, _ = lettering(text)
    return (fine.shape[1] - 2 * pad) / FINE + 2 * STROKE if text else 0


def at_place(fine, pad, base, x, y):
    """(RGBA in screen pixels, left, top) with the text starting at x on the baseline y (fractions welcome)."""
    left, top = int(np.floor(x - pad / FINE)), int(np.floor(y - base / FINE))
    dx, dy = int(round((x - left) * FINE)) - pad, int(round((y - top) * FINE)) - base
    h, w = -(-(fine.shape[0] + dy) // FINE), -(-(fine.shape[1] + dx) // FINE)
    big = np.zeros((h * FINE, w * FINE, 4), np.float32)
    big[dy:dy + fine.shape[0], dx:dx + fine.shape[1]] = fine
    return big.reshape(h, FINE, w, FINE, 4).mean((1, 3)), left, top


def blend(picture, letters, left, top, opacity=1.0):
    """Lay premultiplied letters over a uint8 picture, in place."""
    h, w = letters.shape[:2]
    y0, y1, x0, x1 = max(top, 0), min(top + h, H), max(left, 0), min(left + w, W)
    if y0 >= y1 or x0 >= x1:
        return
    p = letters[y0 - top:y1 - top, x0 - left:x1 - left] * opacity
    old = picture[y0:y1, x0:x1].astype(np.float32)
    picture[y0:y1, x0:x1] = np.clip(np.round(old * (1 - p[..., 3:]) + p[..., :3]), 0, 255)


def layout(rows_):
    """Left edge of every English caption: as near to the Japanese one's middle as the order and GAP allow."""
    want, need = [], []
    for r in rows_:
        w = max(text_width(r["role_en"]), text_width(r["name_en"]) + (INDENT if r["role_en"] else 0))
        want.append(int(r["x"]) + int(r["width"]) / 2 - w / 2)
        need.append(w + GAP)
    room = np.concatenate([[0], np.cumsum(need)[:-1]])
    blocks = []                         # least squares with a fixed order: neighbours that touch share a mean
    for v in np.array(want) - room:
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            v2, n2 = blocks.pop()
            v1, n1 = blocks.pop()
            blocks.append([(v1 * n1 + v2 * n2) / (n1 + n2), n1 + n2])
    free = np.concatenate([[v] * n for v, n in blocks])
    return np.clip(free, BOUNDS[0], BOUNDS[1] + GAP - need[-1] - room[-1]) + room, np.array(need) - GAP


def draw_credits(frames, rows_):
    left, _ = layout(rows_)
    items = []
    for r, x in zip(rows_, left):
        if r["role_en"]:
            items.append((x + STROKE, ROLE, *lettering(r["role_en"])))
        items.append((x + STROKE + (INDENT if r["role_en"] else 0), NAME, *lettering(r["name_en"]))) if r["name_en"] else None
    phases = {}
    for i in range(FIRST, END):
        for k, (x, y, fine, pad, base) in enumerate(items):
            at = round((x - float(offset(i))) * FINE) / FINE
            if at > W + 8 or at + fine.shape[1] / FINE < -8:
                continue
            key = k, at % 1
            if key not in phases:
                phases[key] = at_place(fine, pad, base, at % 1, y)
            pic, px, py = phases[key]
            blend(frames[i], pic, px + int(np.floor(at)), py)


def still_state(i):
    """Opacity and size of the still line, as measured on the Japanese one."""
    if i < STILL_OUT[0]:
        return min(1.0, 0.0515 * (i - 2223.4)), 1 + 0.00136 * max(0, 2262 - i)
    return max(0.0, 1 - 0.067 * (i - 2323)), 1 + 0.0033 * (i - 2323)


def still_line(frames, text):
    """Take the Japanese line off (the background was still before it came) and draw the English one."""
    x0, y0, x1, y1 = STILL_BOX
    plate = np.median(frames[2205:STILL_IN[0], y0:y1, x0:x1], 0).astype(np.float32)
    japanese = np.abs(frames[2300, y0:y1, x0:x1] - plate).max(2) > 12
    japanese = grown(japanese, 5)
    for i in range(STILL_IN[0], STILL_OUT[1]):
        opacity, scale = still_state(i)
        box = frames[i, y0:y1, x0:x1]
        ground = plate
        if i >= 2331:                   # black closes in: tell it from the background through the fading letters
            limit = (plate[..., 2] * (1 - opacity) + 55 * opacity + 221 * opacity) / 2
            ground = np.where((box[..., 2] < limit)[..., None], 0, plate)
        box[japanese] = np.round(ground[japanese]).astype(np.uint8)
        if opacity > 0:
            fine, pad, base = lettering(text, scale)
            wide = fine.shape[1] / FINE - 2 * pad / FINE
            mid = STILL_AT[1] - 5.8                 # it grows from its middle
            pic, px, py = at_place(fine, pad, base, STILL_AT[0] - wide / 2, mid + 5.8 * scale)
            blend(frames[i], pic, px, py, opacity)


# ---------------------------------------------------------------- the movie

def original():
    with build.ROM.open("rb") as disc:
        lba, size = next((lba, size) for path, lba, size, _ in iso9660.listing(disc) if path == DISC)
        disc.seek(lba * 2048)
        return disc.read(size)


def on_disk(name, source=None, like=None):
    """The movie's frames in a file (1 GB, too much for memory): decoded from a PMF, or a copy of another array."""
    file = OUT / name
    if source is not None:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "mpeg", "-i", "-", "-an", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        str(file)], input=source[pmf.HDR:], check=True)
    else:
        with file.open("wb") as f:
            for i in range(0, len(like), 50):
                f.write(like[i:i + 50].tobytes())
    return np.memmap(file, np.uint8, "r+").reshape(-1, H, W, 3)


def redraw(old, report=False):
    """The frames with English credits."""
    new = on_disk("new.rgb", like=old)
    new[FIRST:LAST, Y0:] = clean(old, report)
    table = texts()
    still_line(new, next(r["name_en"] for r in table if r["role"] == "still"))
    draw_credits(new, [r for r in table if r["role"] != "still"])
    return new


def movie():
    source = original()
    key = hashlib.sha1()
    for part in [source] + [p.read_bytes() for p in (TABLE, CREDITS, FONT, Path(__file__), ROOT / "tools/pmf.py")]:
        key.update(hashlib.sha1(part).digest())
    file, stamp = OUT / "ED.PMF", OUT / "ED.key"
    if file.exists() and stamp.exists() and stamp.read_text() == key.hexdigest():
        return file.read_bytes()
    OUT.mkdir(parents=True, exist_ok=True)
    old = on_disk("old.rgb", source)
    new = redraw(old, True)
    changed = np.array([(a != b).any() for a, b in zip(old, new)])
    data = pmf.rebuild(source, new, changed, JOBS)
    bad = pmf.problems(source, data)
    if bad:
        raise ValueError("ED.PMF: " + "; ".join(bad))
    del old, new
    for name in ("old.rgb", "new.rgb"):
        (OUT / name).unlink(missing_ok=True)
    stamp.unlink(missing_ok=True)
    file.write_bytes(data)
    stamp.write_text(key.hexdigest())
    return data


def main(args):
    if not args:
        print(f"{OUT / 'ED.PMF'}: {len(movie())} bytes")
    elif args == ["table"]:
        table = [r for r in texts() if r["role"] != "still"]
        left, width = layout(table)
        for r, x, w in zip(table, left, width):
            old = int(r["x"]) + int(r["width"]) / 2
            print(f"{r['x']:>5} +{r['width']:<4} -> {x:7.1f} +{w:<6.1f} {(x + w / 2 - old) / SPEED / 30:+.2f} s  "
                  f"{r['role_en']} | {r['name_en']}")
    elif args[0] == "sheet" and len(args) > 2:
        wanted = []
        for a in args[2:]:
            span, _, step = a.partition("/")
            lo, _, hi = span.partition("-")
            wanted += range(int(lo), int(hi or lo) + 1, int(step or 1))
        new = movie()
        a, b = on_disk("a.rgb", original()), on_disk("b.rgb", new)
        Image.fromarray(np.concatenate([np.concatenate([a[i], b[i]], 1) for i in wanted])).save(args[1])
        del a, b
        for name in ("a.rgb", "b.rgb"):
            (OUT / name).unlink()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
