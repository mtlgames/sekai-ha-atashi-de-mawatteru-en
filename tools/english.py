"""English text: from the `en` column of script/*.tsv to the strings the game reads, and the English build.

`en` holds paragraphs, not laid-out lines. compose() wraps them for the row's window:
- event dialogue: `[Name]` starts a speaker (tbl/speakers.tsv maps the Japanese names); text is wrapped to 348 px
  and paged three lines at a time. `\\` forces a line break.
- record names become one string token, record descriptions one token per word (tools/strtokens.py), so the game's
  own per-character wrapping breaks lines between words.
- message tables and system strings are written as they are.
"""
import re
from functools import cache
from pathlib import Path

import build
import dtbl
import extract
import fontbin
import insert
import layout
import strtokens

SCRIPT = build.ROOT / "script"
BOXES = build.ROOT / "docs/boxes.tsv"
FONT_PATHS = ("FONT/FONT.BIN.GZ", extract.FIRST + "006_FONT.BIN")
SPEAKER = re.compile(r"%X0004%n(.*?)%X0108\\?")
TAG = re.compile(r"\[([^\]]*)\]\s*")  # [] is a speech without a name, as the hero's in battle talk
CONTROL = re.compile(r"%[CTws][0-9]{3}")
STYLE_GROUP = {1: "dialogue", 3: "dungeon", 7: "narration"}
PAGE = 3
TEXT_X = 108
NARROW, SCALE = 0xA000, 0.68  # condensed letters, for UTF-16 text that is too wide for its window
TIGHT, TIGHT_SCALE = 0xA060, 0.58  # for a one-line label that is too wide even so ("Weapon" in the gear list)
MARK_ADVANCE = 7  # of ’, whose ink is 5 px wide
WIDE_NAME = 161  # wider names get a line of their own
NAME_COLOUR = "%C006"  # the quote marks of the original are gone, so the colour separates name and speech
NO_NAME = f"%X0004%n%X{TEXT_X:04}"
SIGN, SIGN_WIDTH = re.compile(r"\\?　　"), 240  # signs that the original centres with full-width spaces
GATHER = (2, 4, 7, 13, 14, 15, 17, 18, 26, 27, 31, 34, 40, 44, 45)  # town quests of type 1 (u16 at record + 0x78)
SPECIAL = {
    **{f"m037_{n:03d}": ("prompt", 204, 1) for n in range(69, 75)},  # the bag's "you can't discard it" is a small box
    "m037_082": ("list_label", 36, 1),  # the count heading of the quest list starts 36 px from the frame
    # red line under a Pout's description of up to five lines: the game breaks it by character
    "m038_058": ("ability_detail", 152, 1), "m038_059": ("ability_detail", 152, 1),
    # command hints: a second line may run up to the button hints at x303
    **{f"m036_{n:03d}": ("battle_command", 352, 2) for n in range(81, 87)},
    # the field's and dungeon's pop-up: "%X0136%Y0090%R13" is 13 cells from x136, broken by character, 3 lines
    # (in the field the results of a Pout, m038_020-029, are one line in the help bar instead)
    **{f"m038_{n:03d}": ("popup", 208, 2) for n in (5, 8, 9, 15, 19, 52, 53)},
    "m036_006": ("penalty_title", 208, 1),  # x163, frame at x375
    "m038_036": ("quest_ask", 300, 1),  # x77, box to x385
    "m038_011": ("list_label", 36, 1), "m038_033": ("list_label", 36, 1),  # x244, frame at x283
    **{f"m039_{n:03d}": ("popup", 208, 2) for n in (*range(9), *range(11, 16), *range(28, 36))},
    **{f"m039_{n:03d}": ("floor", 68, 1) for n in range(18, 28)},  # plaque x200..281 with corners
    "m038_034": ("pout_count", 104, 1),  # its number stands at x144
    # Pouts with a menu of their own are its title too: x54 to the PP plate at x226
    **{f"r014_{n:03d}_000": ("pout_title", 170, 1) for n in (0, 2, 6)},
    **{f"m043_{n:03d}": ("element", 24, 1) for n in (35, 36, 37)},  # item book: between two numbers
    **{f"m037_{n:03d}": ("part", 40, 1) for n in (61, 62, 63, 64)},  # mimicry page: the name starts at 42 px
    **{f"m036_{n:03d}": ("mimic_line", 208, 1) for n in range(42, 80)},  # x40, frame at x252
    # what a mimicked part can do: the mimicry page writes it from x56, frame at x252 (in a battle's banner any width fits)
    **{f"r007_{n:03d}_000": ("skill", 190, 1) for n in range(592)},
    # "Warpenguin Kaiser's Hands" has 174 px on the page of a battle's mimicry: these three take the narrowest letters
    "r017_016_000": ("mimic_title", 92, 1), "r017_017_000": ("mimic_title", 102, 1),
    "r017_019_000": ("mimic_title", 97, 1),
    # quests that ask for finds: the page "You found an item." writes the name from x32, "Left" at x192
    **{f"r000_{n:03d}_000": ("quest_found", 155, 1) for n in GATHER},
    "m043_030": ("price_label", 60, 1),  # the price starts 64 px to the right of it (item book)
    "m041_069": ("price_head", 36, 1),  # shop list: x260, the comparison pane starts at x300
    # no code reads these two: the status screen shows the condition as an icon (docs/re/tables.md)
    "m037_053": ("undrawn", 84, 1), "m037_054": ("undrawn", 84, 1),
}
BLANK = "{blank}"  # counter words after a number: nothing in English
WORDS = ("_description", "_source")


@cache
def speakers():
    rows = (build.ROOT / "tbl/speakers.tsv").read_text(encoding="utf8").splitlines()[1:]
    return dict(row.split("\t")[:2] for row in rows)


@cache
def boxes():
    """{group: (px, lines per page)}"""
    out = {}
    for line in BOXES.read_text(encoding="utf8").splitlines()[1:]:
        group, _, width, _, note = line.split("\t")
        out[group] = int(width), int(note.split()[0])
    return out


def with_condensed(font):
    """The font with both sets of condensed letters added, and a ’ (the mark of the fake crests) as wide as its ink:
    16 px, a full-width cell, left a gap before the period or quote behind it."""
    out = bytearray(fontbin.Font(font.condensed(NARROW, SCALE)).condensed(TIGHT, TIGHT_SCALE))
    out[font.table[ord("’")] + 4] = MARK_ADVANCE
    return bytes(out)


@cache
def font():
    return fontbin.Font(with_condensed(fontbin.Font()))


def narrow(text, base=NARROW):
    """The same text in the condensed letters. The backslash stays: it is a line break."""
    return "".join(chr(base + ord(c) - 0x20) if "!" <= c <= "~" and c != "\\" else c for c in text)


def limits(row):
    """[(group, px, lines)] of every window the row is shown in, tightest first."""
    if row["id"] in SPECIAL:
        return [SPECIAL[row["id"]]]
    return sorted(((g, *boxes()[g]) for g in layout.groups(row["id"], row["box"], row["jp"])), key=lambda x: x[1])


def fitted(text, row):
    """One-line UTF-16 text, condensed when its tightest window needs it."""
    limit = limits(row)[0][1]

    def fit(part):
        if width(part) <= limit or "%" in part:
            return part
        return narrow(part) if width(narrow(part)) <= limit else narrow(part, TIGHT)

    return "".join(map(fit, re.split(r"(\{lf\}|\\)", text)))


def read_rows():
    """{id: row dict} of every translatable row, in file order."""
    out = {}
    for file in sorted(SCRIPT.glob("[emrsx]*.tsv")) + [SCRIPT / "system.tsv"]:
        lines = file.read_text(encoding="utf8").splitlines()
        head = lines[0].split("\t")
        if "jp" not in head or "id" not in head:
            continue
        for line in lines[1:]:
            row = dict(zip(head, line.split("\t"), strict=True))
            out[row["id"]] = row
    return out


def jp_view(jp):
    """The Japanese with the same [Name] tags the English uses."""
    return SPEAKER.sub(lambda m: f"[{speakers()[m[1]]}]", jp)


def width(text):
    """Pixels on one line; control codes draw nothing, a name slot counts as five wide cells."""
    text = re.sub(r"%s[0-9]{3}", "Ｗ" * 5, text).replace(BLANK, " ")
    return font().width(CONTROL.sub("", text))


def token_width(text):
    """What the wrap hook adds for a token: its ink and one space. The last word of a text has no space of its own."""
    return width(text.rstrip(" ")) + width(" ")


def wrap(text, limit):
    """Lines no wider than limit. `\\` is a hard break, `\\\\` leaves a blank line."""
    out = []
    for part in text.split("\\"):
        line = ""
        for word in part.split(" "):
            trial = f"{line} {word}" if line else word
            if line and width(trial) > limit:
                out.append(line)
                line = word
            else:
                line = trial
        out.append(line)
    return out


def lead(en):
    """Control codes before the first [Name]: a pause, not a line of its own (it left the first row empty)."""
    found = re.match(r"((?:%[A-Za-z][0-9]+)+) ?\[", en)
    return found[1] if found else ""


def segments(en):
    """[(speaker or None, text)]"""
    parts = TAG.split(en[len(lead(en)):])
    out = [(None, parts[0].strip(" "))] if parts[0].strip(" ") else []
    return out + [(parts[i], parts[i + 1].strip(" ")) for i in range(1, len(parts), 2)]


def style(row):
    return layout.styles()[row["id"]]


def column(name):
    """Where a speech starts: x108, or just right of a name wider than the original's column."""
    w = width(name)
    return TEXT_X if w <= boxes()["speaker"][0] or w > WIDE_NAME else 4 + w + 6


def pages(row, en):
    """The lines of a dialogue row: [(speaker or None, line)], blank lines added so that a speech of up to three
    lines never straddles two pages."""
    limit, _ = boxes()[STYLE_GROUP[style(row)]]
    lines = []
    for name, text in segments(en):
        body = wrap(text, limit - (column(name) - TEXT_X if name else 0))
        if name and width(name) > WIDE_NAME:
            body.insert(0, "")  # as in the original, a very long name has the first line to itself
        used = len(lines) % PAGE
        if used and used + len(body) > PAGE and (len(body) <= PAGE or used == PAGE - 1):
            lines += [(None, "")] * (PAGE - used)
        lines += [(name if not i else None, line) for i, line in enumerate(body)]
    if SIGN.match(row["jp"]) or style(row) == 3 and "□□□" in row["jp"]:
        lines = [(name, line if not line or line.startswith('"') else centred(line.strip(" "), min(limit, SIGN_WIDTH)))
                 for name, line in lines]
    return lines


def centred(line, across):
    return " " * max(0, round((across - width(line)) / 2 / width(" "))) + line


def compose(row, en=None):
    """The game string of a row, without tokens."""
    en = row["en"] if en is None else en
    if row["box"] != "dialogue":
        return en
    tail = re.search(r"\\*$", row["jp"])[0]
    lines = [(f"{NAME_COLOUR}%X0004%n{name}%C000%X{column(name):04}" if name else NO_NAME if name == "" else "") + line
             for name, line in pages(row, en)]
    return lead(en) + "\\".join(lines) + tail


def compose_jp(row):
    """The original's lines, without the line breaks that only end the message."""
    return row["jp"].strip("\\").split("\\")


def capacity(key, box):
    """Tokens a record field holds."""
    start = int(key.split("_")[2])
    size = next(size for at, size, _ in dtbl.FIELDS[int(key[1:4])][1:] if at == start)
    return size // 2 - 1


def overflow(row, en):
    """The windows a record description does not fit: the game wraps it by words in each one."""
    return [g for g, px, rows in limits(row) if len(wrap(en, px - 2)) > rows]


def tokenise(row, pool):
    """A record field: whole names as one token, descriptions as one token per word."""
    en = row["en"]
    if not row["box"].endswith(WORDS):
        en = fitted(en, row)
        return pool.token(en) if len(en) > 1 else en
    if overflow(row, en):
        en = narrow(en)
    lines = [re.findall(r"\S+ ?", line) for line in en.split("\\")]
    groups = limits(row)
    if len(groups) == 1:  # one window: break the lines here, as the game's own limit can be wider than the drawn pane
        broken = [re.findall(r"\S+ ?", line) for line in wrap(en, groups[0][1])]
        if sum(map(len, broken)) + len(broken) - 1 <= capacity(row["id"], row["box"]):
            lines = broken
    # every word ends with its space, the last one too: the wrap hook takes the space's 8 px off again
    return "\\".join("".join(pool.token(w.rstrip() + " ") if len(w) > 1 else w for w in line) for line in lines)


def encode(slot, row, pool):
    row = {**row, "en": row["en"].replace(BLANK, " ")}
    if slot.key.startswith("r"):
        return tokenise(row, pool).encode(slot.encoding)
    if slot.key.startswith("m"):
        return fitted(row["en"], row).replace("{lf}", "\n").replace("{cr}", "\r").encode(slot.encoding)
    if slot.key == "e0E57D8" and row["en"] == "'s":
        return b"\xa0"  # the token stub writes it (strtokens.OWNER)
    return extract.codec(slot.encoding).encode(compose(row))


def build_english(out, rows=None):
    rows = rows or read_rows()
    pool = strtokens.Pool(token_width)
    leaves, system = {}, {}
    for paths, data, slots in extract.sources():
        for copy, path in enumerate(paths):
            edits = {s.key: encode(s, rows[s.key], pool) for s in slots
                     if s.key in rows and rows[s.key]["en"]}
            if not edits and path != extract.ELF:
                continue
            body = insert.rebuild(paths[0], data, slots, edits)
            if path == extract.ELF:
                system["/PSP_GAME/SYSDIR/EBOOT.BIN"] = insert.sign(strtokens.patch_elf(body))
            elif path == extract.SFO:
                system["/PSP_GAME/PARAM.SFO"] = body
            else:
                leaves[path] = body
    fonts = set(FONT_PATHS)
    import gfx  # only the build needs it
    import gfx_movie
    system["/PSP_GAME/PIC0.PNG"] = gfx.picture()[2]
    system["/PSP_GAME/USRDIR/MOVIE/ED.PMF"] = gfx_movie.movie()
    redraw = gfx.Redraw()

    def apply(path, raw):
        if path in fonts:
            fonts.remove(path)
            return pool.write(with_condensed(fontbin.Font(raw)))
        return redraw(leaves.pop(path, raw))

    build.build_image(Path(out), apply, system)
    redraw.finish()
    if fonts or leaves:
        raise ValueError(f"unwritten: {fonts} {list(leaves)}")
    print(f"{len(pool.strings)} string tokens, {pool.left} pool bytes left, signed EBOOT verified")
