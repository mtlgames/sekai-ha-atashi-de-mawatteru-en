"""Group ui of gfx.py: battle/result atlas, shop signs, small message images, name entry tabs, XMB description."""
from PIL import Image, ImageDraw, ImageFilter

import typeset

LILITA = "LilitaOne-Regular.ttf"
NARROW = "PT_Sans-Narrow-Web-Bold.ttf"
CLEAR = (0, 0, 0, 0)

RECTS = {
    "103_0": [(53, 14, 20, 10), (154, 12, 93, 13), (0, 52, 221, 16), (0, 114, 132, 22), (0, 135, 127, 20),
              (15, 157, 54, 12), (89, 157, 54, 12), (15, 173, 54, 12), (185, 88, 54, 11), (185, 104, 54, 11),
              (185, 120, 54, 11), (185, 136, 54, 11), (185, 152, 54, 11), (185, 168, 54, 11)],
    "112_0": [(0, 0, 256, 19), (0, 19, 39, 21), (78, 20, 9, 13)],
    "220_0": [(0, 60, 140, 21)],
    "221_0": [(17, 19 + 48 * i, 92, 21) for i in range(5)],
    "1146_0": [(0, 0, 32, 16)],
    "097_6F4": [(0, 40, 30, 24)],
    "483_35D78": [(22, 22, 84, 84)],
    "1765_0": [(0, 42, 128, 14)],
    "PIC0": [(105, 14, 193, 147)],
}


def rects(key):
    return RECTS[key]


def rgba(colour):
    return colour if len(colour) == 4 else (*colour, 255)


# ---- text ----------------------------------------------------------------

def text(string, font, size, fill, strokes=(), aa=True, xscale=1.0):
    """The string cropped to its pixels. `fill` is a colour or a list of colours spread over the glyph rows;
    `strokes` are (width, colour), widest first."""
    # antialiased text is drawn 4x and scaled down: hinting at small sizes spaces the letters unevenly
    k = 4 if aa else 1
    f = typeset.font(font, size * k)
    pad = 8
    canvas = (int(f.getlength(string) / k) + 2 * pad, size * 2 + 2 * pad)

    def mask(width):
        m = Image.new("L", (canvas[0] * k, canvas[1] * k), 0)
        d = ImageDraw.Draw(m)
        if not aa:
            d.fontmode = "1"
        d.text((pad * k, pad * k), string, font=f, fill=255, stroke_width=width * k, stroke_fill=255)
        if k > 1 or xscale != 1.0:
            m = m.resize((int(canvas[0] * xscale), canvas[1]), Image.BOX)
        return m

    inner = mask(0)
    layer = Image.new("RGBA", inner.size, CLEAR)
    for width, colour in strokes:
        part = Image.new("RGBA", inner.size, rgba(colour))
        m = mask(width)
        part.putalpha(m.point(lambda v: v * rgba(colour)[3] // 255))
        layer.alpha_composite(part)
    top, bottom = inner.getbbox()[1], inner.getbbox()[3]
    colours = fill if isinstance(fill, list) else [fill]
    face = Image.new("RGBA", inner.size, CLEAR)
    d = ImageDraw.Draw(face)
    for y in range(inner.height):
        at = min(max((y - top) * len(colours) // (bottom - top), 0), len(colours) - 1)
        d.line((0, y, inner.width, y), fill=rgba(colours[at]))
    face.putalpha(inner)
    layer.alpha_composite(face)
    return layer.crop(layer.getbbox())


def place(image, layer, box):
    """Centre the layer in box = (x, y, w, h); a layer that does not fit is an error."""
    x, y, w, h = box
    if layer.width > w or layer.height > h:
        raise ValueError(f"text {layer.size} does not fit {box}")
    image.alpha_composite(layer, (x + (w - layer.width) // 2, y + (h - layer.height) // 2))


def clear(image, box, colour=CLEAR):
    x, y, w, h = box
    image.paste(colour, (x, y, x + w, y + h))


def bitmap(image, rows, x, y, colour):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == "#":
                image.putpixel((x + i, y + j), rgba(colour[j] if isinstance(colour, list) else colour))


def outline(image, pixels, colour):
    """Paint the 8 neighbours of the set of pixels."""
    around = {(x + dx, y + dy) for x, y in pixels for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - pixels
    for p in around:
        image.putpixel(p, colour)


def word(glyphs, letters, gap=1):
    return [("." * gap).join(glyphs[c][j] for c in letters) for j in range(len(glyphs[letters[0]]))]


def points(rows, x, y):
    return {(x + i, y + j) for j, row in enumerate(rows) for i, c in enumerate(row) if c == "#"}


# ---- 103_0: battle and result atlas ----------------------------------------

POUT = {
    "P": ["###.", "#..#", "#..#", "#..#", "###.", "#...", "#...", "#..."],
    "O": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "U": ["#..#", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
}

SMALL = {
    "H": ["#.#", "#.#", "#.#", "###", "#.#", "#.#", "#.#"],
    "O": ["###", "#.#", "#.#", "#.#", "#.#", "#.#", "###"],
    "L": ["#..", "#..", "#..", "#..", "#..", "#..", "###"],
    "Y": ["#.#", "#.#", "#.#", ".#.", ".#.", ".#.", ".#."],
    "F": ["###", "#..", "#..", "##.", "#..", "#..", "#.."],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "R": ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "#.#"],
    "E": ["###", "#..", "#..", "##.", "#..", "#..", "###"],
    "C": ["###", "#..", "#..", "#..", "#..", "#..", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
}


def wag(image):
    dark = (86, 18, 36, 255)
    clear(image, (53, 14, 20, 10), dark)
    fill = [(252, 231, 230), (251, 214, 216), (241, 202, 198), (229, 177, 178), (235, 158, 165), (236, 133, 156),
            (230, 114, 140), (227, 100, 140)]
    bitmap(image, word(POUT, "POUT"), 54, 15, fill)


def elements(image, old):
    white, dark = (255, 255, 255, 255), (71, 53, 23, 255)

    def ink(p):
        r, g, b, a = p
        return a > 200 and (min(r, g, b) > 215 or max(r, g, b) < 90)

    for i, name in enumerate(("HOLY", "FIRE", "ICE", "ETC")):
        left = 150 + 25 * i
        cx, cy = left + 12.5, 12.5
        for y in range(12, 25):
            for x in range(left, left + 25):
                if (x - cx) ** 2 + (y - cy) ** 2 > 95 or not ink(old.getpixel((x, y))):
                    continue
                mx, my = int(2 * cx) - 1 - x, int(2 * cy) - y
                sources = [old.getpixel((x, my)), old.getpixel((mx, my)), old.getpixel((mx, y))]
                sources += [old.getpixel((x, k)) for k in range(y, 3, -1)]
                image.putpixel((x, y), next(p for p in sources if not ink(p)))
        rows = word(SMALL, name)
        x = left + 13 - (len(rows[0]) + 1) // 2
        outline(image, points(rows, x, 15), dark)
        bitmap(image, rows, x, 15, white)


# 10 x 10 pictograms, in the order of the discs
ICONS = [
    # poison: skull
    ["..######..", ".########.", "##########", "#..####..#", "#..####..#", "####..####", ".########.",
     "..######..", "..#.##.#..", ".........."],
    # drunk: spiral
    ["..######..", ".#......#.", "#..####..#", "#.#....#.#", "#.#.##.#.#", "#.#..#.#.#", "#.#..#...#",
     "#..##....#", ".#......#.", "..######.."],
    # sleep: Z
    ["..........", ".########.", ".########.", "......##..", ".....##...", "....##....", "...##.....",
     ".########.", ".########.", ".........."],
    # stagger: star
    ["....##....", "....##....", "...####...", "##########", ".########.", "..######..", "..######..",
     ".###..###.", ".##....##.", ".........."],
    # frozen: snowflake
    ["....##....", ".#..##..#.", "..#.##.#..", "...####...", "##########", "##########", "...####...",
     "..#.##.#..", ".#..##..#.", "....##...."],
    # seal: padlock
    ["...####...", "..##..##..", "..#....#..", "..#....#..", ".########.", ".###..###.", ".###..###.",
     ".####.###.", ".########.", ".........."],
    # reflect: arrow bouncing back
    ["..........", "...#......", "..##......", ".#######..", "########..", ".#######..", "..##..##..",
     "...#..##..", "......##..", "......##.."],
    # paralysis: lightning
    ["......###.", ".....###..", "....###...", "...###....", "..######..", "....###...", "...###....",
     "..##......", ".##.......", ".#........"],
    # silence: three dots
    ["..........", "..........", "..........", "..........", "##..##..##", "##..##..##", "..........",
     "..........", "..........", ".........."],
    # barriers: shield
    ["##########", "##########", "##########", "##########", "##########", ".########.", ".########.",
     "..######..", "...####...", "....##...."],
    None,
    None,
    # power up: arrow
    ["....##....", "...####...", "..######..", ".########.", "##########", "...####...", "...####...",
     "...####...", "...####...", ".........."],
]
# outline, disc, pictogram
DISCS = [
    ((16, 40, 6), (1, 133, 35), (157, 253, 178)),
    ((49, 16, 66), (239, 16, 214), (247, 206, 247)),
    ((2, 52, 48), (39, 192, 179), (255, 255, 255)),
    ((49, 25, 8), (255, 251, 197), (250, 190, 18)),
    ((34, 16, 73), (72, 80, 254), (255, 255, 255)),
    ((48, 1, 61), (135, 20, 213), (224, 176, 255)),
    ((16, 40, 6), (89, 255, 44), (187, 255, 101)),
    ((48, 36, 16), (255, 174, 1), (255, 232, 189)),
    ((41, 40, 41), (80, 80, 81), (255, 255, 255)),
    ((64, 61, 1), (255, 243, 1), (255, 251, 197)),
    ((66, 0, 0), (255, 0, 0), (253, 194, 195)),
    ((1, 19, 61), (1, 78, 253), (212, 220, 225)),
    ((62, 12, 4), (243, 56, 22), (255, 222, 1)),
]
ROUND = [(5, 10), (3, 12), (2, 13), (1, 14), (1, 14)] + [(0, 15)] * 6 + [(1, 14), (1, 14), (2, 13), (3, 12), (5, 10)]


def discs(image):
    shape = {(x, y) for y, (a, b) in enumerate(ROUND) for x in range(a, b + 1)}
    edge = {(x, y) for x, y in shape if not {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)} <= shape}
    for i, (dark, mid, light) in enumerate(DISCS):
        left = 1 + 17 * i
        for x, y in shape:
            image.putpixel((left + x, 52 + y), rgba(dark if (x, y) in edge else mid))
        rows = ICONS[i] or ICONS[9]
        glyph = points(rows, left + 3, 55)
        outline(image, glyph, rgba(dark))
        for p in glyph:
            # the green reflect disc has little contrast between its two greens
            image.putpixel(p, rgba((255, 255, 255) if i == 6 else light))


def banners(image, old):
    note = old.crop((0, 114, 16, 134))
    clear(image, (0, 114, 132, 21))
    fill = [(255, 232, 189), (250, 218, 184), (253, 194, 195), (252, 177, 176), (247, 168, 169), (253, 155, 158),
            (255, 130, 133), (255, 102, 114)]
    level = text("Level Up!", LILITA, 18, fill, [(1, (2, 0, 1))])
    # the original note sprite (15 px of ink) and the words, centred together
    left = (132 - 15 - 3 - level.width) // 2
    image.alpha_composite(note.crop((0, 0, 16, 20)), (left, 114))
    place(image, level, (left + 18, 114, level.width, 21))

    clear(image, (0, 135, 127, 20))
    fill = [(253, 204, 207), (252, 223, 224), (253, 204, 207), (253, 194, 195), (249, 188, 187), (247, 168, 169)]
    learned = text("Mimicry Learned!", LILITA, 15, fill, [(2, (103, 16, 22)), (1, (153, 65, 72))])
    place(image, learned, (0, 135, 127, 20))


# left, top of the pill and its label
PILLS = [
    (171, 86, "Current Head"), (171, 102, "Current Hands"), (171, 118, "Current Body"), (171, 134, "Current Feet"),
    (171, 150, "New Head"), (171, 166, "New Hands"), (1, 155, "New Body"), (75, 155, "New Feet"),
    (1, 171, "New Magic"),
]


def pills(image, old):
    for left, top, label in PILLS:
        ink = min((old.getpixel((x, y)) for x in range(left + 18, left + 64) for y in range(top + 2, top + 13)),
                  key=lambda p: sum(p[:3]))
        for y in range(top + 2, top + 13):
            flat = old.getpixel((left + 68, y))
            for x in range(left + 14, left + 68):
                image.putpixel((x, y), flat)
        place(image, text(label, NARROW, 10, ink, aa=False), (left + 14, top + 2, 55, 11))


def atlas(image):
    old = image.copy()
    wag(image)
    elements(image, old)
    discs(image)
    banners(image, old)
    pills(image, old)


# ---- the rest --------------------------------------------------------------

def spell(image):
    """112_0: line 1 replaces both lines; WP becomes PP with the P of MP."""
    p = image.crop((87, 20, 96, 33))
    clear(image, (0, 0, 256, 19))
    clear(image, (0, 19, 39, 21))
    clear(image, (78, 20, 9, 13))
    image.paste(p, (78, 20))
    line = text("Paro learned the enemy's spell!", LILITA, 17, (255, 255, 255),
                [(2, (0, 0, 0, 120)), (1, (7, 7, 7))], xscale=0.98)
    if line.width > 240:
        raise ValueError(f"line 1 is {line.width} px")
    image.alpha_composite(line, (2, (19 - line.height) // 2))


def dinner(image):
    clear(image, (0, 60, 140, 21))
    label = text("Today's Dinner", LILITA, 17, (255, 150, 87), [(2, (0, 0, 0)), (1, (119, 70, 40))])
    place(image, label, (0, 60, 140, 21))


def signs(image):
    old = image.copy()
    names = ("Arms Shop", "Item Shop", "Inn", "Plaza", "Shady House")
    for i, name in enumerate(names):
        top = 48 * i
        for y in range(top + 19, top + 40):
            for x in range(22, 105):
                # the five boards are the same wood: grain of the Inn board left of its letters, mirrored
                at = (x - 22) % 40
                image.putpixel((x, y), old.getpixel((22 + (at if at < 20 else 39 - at), 96 + y - top)))
        label = text(name, LILITA, 15, (255, 255, 255), [(2, (11, 11, 11, 150)), (1, (11, 11, 11))],
                     xscale=0.9)
        place(image, label, (18, top + 20, 90, 20))


def hm(image):
    big = {
        "H": ["##..##", "##..##", "##..##", "##..##", "######", "##..##", "##..##", "##..##", "##..##"],
        "m": ["........", "........", "........", "#######.", "##.##.##", "##.##.##", "##.##.##", "##.##.##",
              "##.##.##"],
        ".": ["..", "..", "..", "..", "..", "..", "..", "##", "##"],
    }
    clear(image, (0, 0, 32, 16))
    rows = [a + ".." + b + "." + c for a, b, c in zip(big["H"], big["m"], word(big, "..."))]
    x = (32 - len(rows[0])) // 2
    glyph = points(rows, x, 2)
    outline(image, glyph, (11, 11, 11, 255))
    bitmap(image, rows, x, 2, (255, 255, 255))


def emote(image):
    clear(image, (0, 40, 30, 24))
    d = ImageDraw.Draw(image)
    black = (0, 0, 0, 255)
    # M
    d.rectangle((1, 43, 3, 61), fill=black)
    d.rectangle((13, 43, 15, 61), fill=black)
    for i in range(6):
        d.rectangle((3 + i, 44 + 2 * i, 5 + i, 47 + 2 * i), fill=black)
        d.rectangle((11 - i, 44 + 2 * i, 13 - i, 47 + 2 * i), fill=black)
    bitmap(image, [
        ".#######..",
        "#########.",
        "##....###.",
        ".......###",
        "..########",
        ".#########",
        "###....###",
        "###....###",
        "###...####",
        ".#########",
        "..####.###",
    ], 19, 51, black)


def snowflake(image):
    """483_35D78: the brushed kanji becomes a snowflake; ring and circles stay."""
    hole = image.getpixel((0, 0))
    for y in range(22, 106):
        for x in range(22, 106):
            if (x - 63.5) ** 2 + (y - 63.5) ** 2 <= 42 ** 2:
                image.putpixel((x, y), hole)
    k = 4
    mask = Image.new("L", (128 * k, 128 * k), 0)
    d = ImageDraw.Draw(mask)

    def stroke(a, b, w0, w1):
        """A tapered brush stroke."""
        steps = 40
        for n in range(steps + 1):
            t = n / steps
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            r = (w0 + (w1 - w0) * t) / 2
            d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=255)

    import math
    for arm in range(6):
        angle = math.radians(60 * arm - 90)

        def at(dist, side=0.0):
            a = angle + side
            return 63.5 + dist * math.cos(a), 63.5 + dist * math.sin(a)

        stroke(at(0), at(37), 8, 3)
        for base, length, width in ((16, 13, 5.5), (27, 9, 4.5)):
            start = at(base)
            for side in (-1, 1):
                a = angle + side * math.radians(48)
                end = start[0] + length * math.cos(a), start[1] + length * math.sin(a)
                stroke(start, end, width, 1.5)
    d.regular_polygon((63.5 * k, 63.5 * k, 9 * k), 6, rotation=0, fill=255)

    stops = [(0.0, (198, 202, 204)), (0.18, (91, 202, 204)), (0.4, (52, 131, 204)), (0.55, (35, 88, 160)),
             (0.7, (59, 147, 204)), (0.85, (99, 202, 204)), (1.0, (198, 202, 204))]

    def shade(t):
        for (a, c0), (b, c1) in zip(stops, stops[1:]):
            if t <= b:
                f = (t - a) / (b - a)
                return tuple(round(p + (q - p) * f) for p, q in zip(c0, c1))
        return stops[-1][1]

    face = Image.new("RGB", (128, 128))
    for y in range(128):
        for x in range(128):
            face.putpixel((x, y), shade(min(max((x * 0.6 + y - 38) / 128, 0), 1)))
    small = mask.resize((128, 128), Image.LANCZOS)
    rim = mask.filter(ImageFilter.MaxFilter(2 * k + 1)).resize((128, 128), Image.LANCZOS)
    layer = Image.new("RGBA", (128, 128), (161, 187, 222, 255))
    layer.putalpha(rim)
    front = face.convert("RGBA")
    front.putalpha(small)
    layer.alpha_composite(front)
    for y in range(128):
        for x in range(128):
            p = layer.getpixel((x, y))
            if p[3] > 24:
                image.putpixel((x, y), p)


def tabs(image):
    fill = [(255, 194, 223), (255, 182, 216), (255, 168, 208), (255, 152, 199), (255, 134, 189), (255, 117, 179),
            (255, 99, 168), (255, 81, 158), (255, 65, 149), (255, 51, 141)]
    clear(image, (0, 42, 128, 14))
    for left, name in ((0, "Hiragana"), (64, "Katakana")):
        label = text(name, LILITA, 12, fill, [(1, (72, 15, 15))])
        if label.width > 62 or label.height > 14:
            raise ValueError(f"{name}: {label.size}")
        # the same top, so both words share a baseline
        image.alpha_composite(label, (left + 1 + (62 - label.width) // 2, 42))


def description(image):
    """PIC0: the cream panel is flat where the text is."""
    clear(image, (105, 14, 193, 147), image.getpixel((200, 12)))
    pink, white = (255, 61, 139), (255, 255, 255)

    def line(string, centre, top, size, fill, glow, xscale=1.0):
        layer = text(string, LILITA, size, fill, [(3, (*glow, 90)), (2, glow)], xscale=xscale)
        if layer.width > 190:
            raise ValueError(f"{string}: {layer.width} px")
        image.alpha_composite(layer, (centre - layer.width // 2, top))

    line("My World, My Way", 201, 17, 18, pink, white)
    line("~Princess of Light and Dark~", 201, 40, 14, pink, white)
    body = ("A selfish princess and", "her self-centered quest!", "Pout all you like in",
            "the \"RPG that's all about me!\"")
    for i, string in enumerate(body):
        line(string, 201, 68 + 22 * i, 15, white, pink, xscale=0.86)


DRAW = {
    "103_0": atlas, "112_0": spell, "220_0": dinner, "221_0": signs, "1146_0": hm, "097_6F4": emote,
    "483_35D78": snowflake, "1765_0": tabs, "PIC0": description,
}


def draw(key, image):
    image = image.convert("RGBA")
    DRAW[key](image)
    return image
