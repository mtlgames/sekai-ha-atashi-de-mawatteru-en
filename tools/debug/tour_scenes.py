"""The scenes of tour.py: {name: (save it boots with, function of a Tour)}.

Lists are filled through the inventory, discovery flags and record swaps; every page and every opened entry is shot."""
import functools
import re

import drive
import scenes
import tour
import viewer

import english  # noqa: E402
import extract  # noqa: E402

LOAD, MAP, TOWN = scenes.LOAD, scenes.MAP, scenes.TOWN
FIELD = scenes.FIELD + ["tap cross", "90 -"]
INN = TOWN + ["20 left", "90 -", "tap circle", "200 -", "tap circle", "90 -"]
MENU = MAP + ["tap triangle", "60 -"]
STEP = "20 40"  # a cursor move: frames held, frames after

MONSTERS = 0x306D8  # from *(VM_GLOBAL): discovery bits
POUTS = 0x306AC     # known Pouts, one bit each (event command 4A sets them)
SPELLS = tour.PARTY + 0x1C  # known spells, one bit each
PP = 0x2E426        # s16 maximum, s16 now (read at 0x08851690, from *(VM_GLOBAL) + 0x40)
QUESTS = 0x30188   # s16 per personal quest: 2 shows its giver and text


def entries(t, label, count, per_page=8, key="down", page="right"):
    """Shoot a list of `count` entries with the cursor on each, page by page."""
    for n in range(count):
        t.shot(f"{label}{n}")
        if n + 1 == count:
            break
        if n % per_page == per_page - 1:
            t.do(f"tap {key} {STEP}", f"tap {page} {STEP}")  # back to the first row, then the next page
        else:
            t.do(f"tap {key} {STEP}")


def until(t, key, most=30, button="circle", shots=""):
    """Tap until script row `key` is drawn (talk before a menu has other page counts in English)."""
    row = english.read_rows()[key]
    want = squeeze((row["en"] if t.english else row["jp"]).replace("{lf}", ""))
    for n in range(most):
        rows = [squeeze(t.names.plain(t.names.expand(r.text)) if t.names else r.text)
                for r in t.log.joined(t.log.rows)]
        if want in rows or want in "".join(rows):  # typed text comes line by line
            t.do("60 -")
            return
        if shots:
            t.shot(f"{shots}{n}")
        t.do(f"tap {button} 20 60")
    raise ValueError(f"{key} ({want}) was not drawn in {most} taps")


def shop(t, steps, menu, name):
    """A town shop: its menu with each help line, then each list, the question before a purchase and the answers."""
    t.do(*TOWN)
    t.poke(t.vm + tour.MONEY, "I", 99999)
    t.inventory([0, 1, 2, 1001, 1002, 2001, 2002, 4000, 4001])
    t.do(*steps, "tap circle", "200 -")
    until(t, menu)
    for n in range(5):
        t.shot(f"{name}_menu{n}")
        t.do(f"tap down {STEP}")
    for n in range(4):
        t.do("tap circle", "60 -")
        t.shot(f"{name}{n}_list")
        t.do(f"tap down {STEP}")
        t.shot(f"{name}{n}_second")
        t.do("tap circle", "30 -")
        t.shot(f"{name}{n}_ask")
        t.do("tap circle", "30 -")
        t.shot(f"{name}{n}_answer")
        t.do("tap circle", "30 -")
        t.shot(f"{name}{n}_after")
        until(t, menu, button="cross")
        t.shot(f"{name}{n}_back")
        t.do(*[f"tap down {STEP}"] * (n + 1))


def strong(t, bag=range(12)):
    """High HP, MP and PP, every spell and Pout, and a bag with these items."""
    member = t.vm + tour.PARTY
    t.poke(member + 0x26, "HHHH", 901, 902, 903, 904)  # HP, max HP, MP, max MP
    t.poke(t.vm + PP, "HH", 99, 98)
    t.poke(t.vm + SPELLS, "I", 0x3FFFFFFF)
    t.game.write(t.vm + POUTS, b"\xff" * 8)
    t.inventory(bag)


def fight(t):
    """From the field save into a battle, up to the first choice of command."""
    t.do(*LOAD, "300 -")
    strong(t)
    t.do("tap down", "tap circle", "200 -")
    for _ in range(7):
        t.do("20 down", "100 -", "tap circle", "100 -")
    until(t, "m036_081", most=14, shots="start")


def find_pp(t):
    """Scratch: which halfword does the menu show as PP?"""
    t.do(*LOAD, "300 -", "tap cross", "90 -")
    places = [*range(0x30180, 0x30240, 2), *range(tour.PARTY + 0x10, tour.PARTY + 0x24, 2),
              *range(tour.PARTY + 0x36, tour.PARTY + 0x7C, 2)]
    for first in range(0, len(places), 12):
        old = {at: t.game.mem(t.vm + at, 2) for at in places[first:first + 12]}
        for n, at in enumerate(old):
            t.poke(t.vm + at, "H", 71 + n)
        t.log.take()
        t.do("tap triangle 20 60")
        drawn = [(r.x, r.y, r.text) for r in t.log.take() if r.x < 480 and r.text.strip("　").isdigit()]
        print("PP?", hex(places[first]), drawn, flush=True)
        t.do("tap cross 20 40")
        for at, data in old.items():
            t.game.write(t.vm + at, data)


def battle_menus(t):
    fight(t)
    t.shot("attack")
    for name in ("magic", "pout", "item"):
        t.do("tap right")
        t.shot(name)
        t.do("tap circle")
        for n in range(3):
            t.shot(f"{name}_list{n}")
            t.do(f"tap down {STEP}")
        t.do("tap cross")
        t.shot(f"{name}_back")
    t.do("tap right")
    t.shot("defend")
    t.do("tap right")
    t.shot("run")


def bestiary(t):
    """Every monster: 13 pages of names, then every description window (the text swapped behind one model)."""
    t.do(*LOAD, *scenes.SCENES["bestiary"][2][1:], "tap circle", "120 -")
    t.shot("undiscovered")
    t.do("tap right 20 40")
    t.shot("undiscovered2")
    t.do("tap left 20 40", "tap cross", "60 -")
    t.game.write(t.vm + MONSTERS, b"\xff" * 19)  # tested at 0x0889E718
    t.do("tap circle", "120 -")
    for page in range(13):
        t.shot(f"page{page + 1}")
        t.do("tap right 20 40")
    monsters = tour.Records(t, 18)
    t.do("tap circle", "90 -", "tap triangle", "60 -")
    t.shot("model")
    for record in monsters.filled():
        monsters.put(0, record)
        t.do("tap triangle 20 20", "tap triangle 20 30")
        t.shot(f"text{record}")


def bag(t, part):
    """The items menu with every item, weapon, piece of gear and ingredient, each opened."""
    ids = [kind + record for table, kind in ((6, 0), (33, 1000), (5, 2000), (35, 4000))
           for record in tour.distinct(t.iso, table)]
    ids = ids[part * 80:(part + 1) * 80]
    t.do(*MAP)
    t.inventory(ids)
    t.do("tap triangle", "60 -", "tap down", "tap down", "tap circle", "60 -")
    entries(t, "item", len(ids))


def spells(t):
    t.do(*MAP)
    t.poke(t.vm + SPELLS, "I", 0x3FFFFFFF)
    t.do("tap triangle", "60 -", "tap down", "tap down", "tap down", "tap circle", "60 -")
    entries(t, "spell", 29, per_page=6)


def pouts(t):
    """The Pout list of the field, then every name and description behind its first entry."""
    t.do(*FIELD)
    t.game.write(t.vm + POUTS, b"\xff" * 8)
    t.do("tap square", "90 -")
    entries(t, "pout", 7)
    pouts = tour.Records(t, 14)
    todo = pouts.filled()
    for start in range(7, len(todo), 7):
        group = todo[start:start + 7]
        t.do("tap cross", "60 -")
        for target, source in enumerate(group):
            pouts.put(target, source)
        t.do("tap square", "90 -")
        for n in range(len(group)):
            t.shot(f"pout{start + n}")
            t.do(f"tap down {STEP}")


def food(t):
    t.do(*INN, "tap circle", "90 -")
    t.shot("menu")
    dishes = tour.Records(t, 2)
    todo = dishes.filled()
    for start in range(0, len(todo), 3):
        t.do("tap cross", "60 -")
        for target, source in enumerate(todo[start:start + 3]):
            dishes.put(target, source)
        t.do("tap circle", "60 -")
        for n in range(len(todo[start:start + 3])):
            t.shot(f"dish{start + n}")
            t.do(f"tap down {STEP}")


def quests(t):
    """The quest board and the personal quests (give them status 2: giver and text are shown)."""
    t.do(*LOAD)
    t.poke(t.vm + QUESTS, "20h", *[2] * 20)
    t.do(*scenes.SCENES["quest_board"][2][1:])
    t.shot("board")
    t.do(f"tap down {STEP}")
    t.shot("board2")
    t.do(f"tap up {STEP}", f"tap right {STEP}")
    entries(t, "personal", 20, per_page=99)


def catalog(t):
    """The item book, first as the player finds it, then with every entry known."""
    t.do(*INN, "tap down", "tap down", "tap circle", "120 -")
    t.shot("menu")
    t.do("tap down", "tap circle", "60 -")
    t.shot("types")
    for kind in range(7):
        t.do("tap circle", "60 -")
        t.shot(f"type{kind}_undiscovered")
        book = t.game.u32(0x088EB7A4)
        t.game.write(t.game.u32(book + 0x28), b"\xff" * 40)
        t.do(f"tap down {STEP}", f"tap up {STEP}")
        t.shot(f"type{kind}_entry")
        t.do(f"tap right {STEP}")
        t.shot(f"type{kind}_page2")
        t.do("tap cross", "60 -", f"tap down {STEP}")


def probe(t):
    """Scratch scene: commands from work/qa/probe.txt (first line: nothing). For finding routes."""
    lines = (drive.ROOT / "work/qa/probe.txt").read_text(encoding="utf-8").splitlines()
    for line in lines:
        word, _, rest = line.partition(" ")
        if word == "shot":
            t.shot(rest)
        elif word == "py":
            exec(rest, {**globals(), "t": t})
        elif line:
            t.do(line)


@functools.cache
def event_messages():
    """[(instruction, [English row id of each string])] of every message and choice menu, in script order."""
    return [(ins, [f"s{name[:3]}_{off:05X}" for _, _, off, _ in group])
            for name, script in viewer.scripts().items()
            for ins, group in ((g[0][0], g) for g in grouped(script.strings()))]


def grouped(strings):
    out = {}
    for item in strings:
        out.setdefault(id(item[0]), []).append(item)
    return out.values()


def events(t, picked):
    """Messages in the game's own box, every page. The game's buffer must hold the English line."""
    rows = english.read_rows()
    slots = {slot.key: slot for _, _, found in extract.sources() for slot in found
             if slot.key[0] == "s" and slot.key in rows and rows[slot.key]["en"]}
    view = viewer.Viewer(t.game)
    t.log.take()
    for ins, keys in picked:
        texts = [english.encode(slots[key], rows[key], None) if key in slots else b"" for key in keys]
        held = view.show(ins, texts, wait=20)
        want = " | ".join([text.decode("cp932") for text in texts] + ["", ""][:3 - len(texts)])
        if ins.op == 0x25:
            want = viewer.TIMING.sub(b"", texts[0]).decode("cp932")
        if held != want:
            t.problems.append(f"{keys[0]}: the game holds {held!r}, the script has {want!r}")
        t.shown.update(key for key in keys if key in slots)
        count = -(-len(want.rstrip("\\").split("\\")) // english.PAGE) if ins.op == 0x25 else 1
        typed = ""
        for page in range(count):
            if page:
                t.do("tap circle 20 20")
            settle(t)
            typed += "".join(row.text for row in t.shot(f"{keys[0]}_p{page + 1}"))
        parts = [re.escape(squeeze(part)) for part in re.split(r"%s[0-9]{3}", want)]  # %s000: the hero's name
        if ins.op == 0x25 and not re.fullmatch(".+?".join(parts), squeeze(typed)):
            t.problems.append(f"{keys[0]}: drawn {squeeze(typed)!r}, the script has {squeeze(want)!r}")


def settle(t):
    """Wait until the message has nothing more to type."""
    for _ in range(60):
        before = len(t.log.rows)
        t.game.step(20)
        if len(t.log.rows) == before and before:
            return
    t.problems.append(f"shot {t.count}: no end of typing")


def squeeze(text):
    """Text without control codes, line breaks and spaces."""
    return re.sub(r"%s[0-9]{3}|%[A-Zw][0-9]{3,4}|%n|[\\\s\u3000]", "", text)


EVENT_PARTS = 15


def event_part(t, n):
    found = event_messages()
    size = -(-len(found) // EVENT_PARTS)
    events(t, found[n * size:(n + 1) * size])


def event_sample(t):
    """A few of each message style, the longest first: to check the viewer's timing."""
    styles = {}
    for ins, keys in event_messages():
        styles.setdefault((ins.op, ins.args[0][1] if ins.op == 0x25 else 0), []).append((ins, keys))
    rows = english.read_rows()
    events(t, [m for (op, style), group in styles.items() if (op, style) != (0x25, 1)
               for m in sorted(group, key=lambda m: -len(rows[m[1][0]]["en"]))[:5]])


SCENES = {
    "probe": ("field", probe),
    "find_pp": ("field", find_pp),
    "battle_menus": ("field", battle_menus),
    "arms_shop": ("field", functools.partial(shop, steps=["20 down", "90 -"], menu="m041_000", name="arms")),
    "event_sample": ("world", event_sample),
    **{f"events{n:02d}": ("world", functools.partial(event_part, n=n)) for n in range(EVENT_PARTS)},
    "bestiary":("field", bestiary),
    "catalog": ("field", catalog),
    "spells": ("world", spells),
    "pouts": ("field", pouts),
    "food": ("field", food),
    "quests": ("field", quests),
    **{f"bag{n}": ("world", functools.partial(bag, part=n)) for n in range(6)},
}
