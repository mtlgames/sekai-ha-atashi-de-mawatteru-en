"""The scenes of tour.py: {name: (save it boots with, function of a Tour)}.

Lists are filled through the inventory, discovery flags and record swaps; every page and every opened entry is shot."""
import collections
import functools
import re
import struct

import drive
import scenes
import tour
import viewer

import english  # noqa: E402

LOAD, MAP, TOWN = scenes.LOAD, scenes.MAP, scenes.TOWN
FIELD = scenes.FIELD + ["tap cross", "90 -"]
INN = TOWN + ["20 left", "90 -", "tap circle", "200 -", "tap circle", "90 -"]
MENU = MAP + ["tap triangle", "60 -"]
STEP = "20 40"  # a cursor move: frames held, frames after

SLOTS = {}  # the event strings of the dump, {id: extract.Slot}: tour.run fills it
MONSTERS = 0x306D8 # from *(VM_GLOBAL): discovery bits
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


def in_shop(t, bag, money):
    """The item shop's menu, cursor on its first entry."""
    t.do(*TOWN)
    t.poke(t.vm + tour.MONEY, "I", money)
    t.inventory(bag)
    t.do("20 left", "90 -", "20 left", "90 -", "tap circle", "200 -")
    until(t, "m041_006")


def shop_refusals(t):
    """No money, a full bag, nothing to sell, a thing that can't be sold."""
    in_shop(t, [0, 40, 81, 1001, 2060], 0)
    steps(t, "tap circle", "tap circle", "tap circle", "tap cross", "tap cross")
    t.poke(t.vm + tour.MONEY, "I", 99999)
    t.inventory([1] * 104)
    steps(t, "tap circle", "tap circle", "tap circle", "tap circle", "tap cross", "tap cross")
    t.inventory([0, 40, 81, 1001, 2060])
    t.do("tap down 20 40")
    t.shot("sell_menu")
    t.do("tap circle", "60 -")
    for n in range(5):
        t.shot(f"sell{n}")
        t.do("tap circle", "40 -")
        t.shot(f"sell{n}_ask")
        t.do("tap circle", "40 -")
        t.shot(f"sell{n}_answer")
        t.do(f"tap down {STEP}")
    t.do("tap cross", "60 -", "tap cross", "60 -")
    t.inventory([])
    t.do("tap circle", "60 -")
    t.shot("empty")


def shop_lines(t):
    """The shop's other questions and answers, read in the place of "Buy it?". 42 and 44 are the inn's: inn_hungry."""
    in_shop(t, [0], 99999)
    t.do("tap circle", "60 -")
    for n in [39, 28, 29, 30, 31, 32, 33, 36, 37, 40, 41, 46, 89]:
        t.message(41, 39, n)
        t.do("tap circle", "40 -")
        t.shot(f"line{n}")
        t.do("tap cross", "40 -")


def strong(t, bag=range(12)):
    """High HP, MP and PP, every spell and Pout, and a bag with these items."""
    member = t.vm + tour.PARTY
    t.poke(member + 0x26, "HHHH", 901, 902, 903, 904)  # HP, max HP, MP, max MP
    t.poke(t.vm + PP, "HH", 99, 98)
    t.poke(t.vm + SPELLS, "I", 0x3FFFFFFF)
    t.game.write(t.vm + POUTS, b"\xff" * 8)
    t.inventory(bag)


def mimic(t):
    """Win with the slime along: she may take over the monster's looks and skill."""
    fight(t, friend=True)
    until(t, "m036_098", most=20, shots="win")
    t.shot("learned")

    t.do("tap circle", "30 -")
    t.shot("ask")
    t.do("tap cross", "30 -")
    battle = t.game.u32(0x088E936C)
    t.poke(0x08879528, "I", 0)  # else: no part left to learn, the battle ends

    def again():
        t.poke(battle + 0x1C, "I", 0x2F)  # the state that looks for a part to learn and draws the page
        t.poke(battle, "I", 0)
        t.do("90 -")

    names = tour.Records(t, 17)
    rows = english.read_rows()
    widest = sorted(names.filled(), key=lambda n: -english.width(rows[f"r017_{n:03d}_000"]["en"]))[:4]
    for part, n in zip((95, 96, 97, 94), widest):  # head, hands, body, feet in the place of "Head"
        t.message(36, 94, part)
        names.put(128, n)
        again()
        t.shot(f"name{n}")
        if f"r017_{n:03d}_000" not in t.drawn():
            raise ValueError(f"name {n} not drawn")
    names.put(128, 128)
    for n in range(42, 80):
        for slot in (42, 44, 46, 54, 56, 58, 61, 66, 76, 79):  # "can't equip", one per part
            t.message(36, slot, n)
        again()
        t.shot(f"line{n}")
        if f"m036_{n:03d}" not in t.shown:
            raise ValueError(f"line {n} not drawn")
    t.do("tap circle", "30 -", "tap circle", "60 -")
    t.shot("mimicked")
    t.do("tap circle", "60 -")
    t.shot("after")


def fight(t, hp=901, until_row="m036_081", most=14, friend=False):
    """From the field save into a battle, up to the first choice of command."""
    t.do(*LOAD, "300 -")
    strong(t)
    if friend:
        companions(t)
    t.poke(t.vm + tour.PARTY + 0x26, "H", hp)  # a battle keeps its own copy
    t.do("tap down", "tap circle", "200 -")
    for _ in range(7):
        t.do("20 down", "100 -", "tap circle", "100 -")
    until(t, until_row, most=most, shots="start")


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


def battle_empty(t):
    """Magic and items with none to use."""
    fight(t)
    t.poke(t.vm + SPELLS, "I", 0)
    t.inventory(())
    for moves, name in ((1, "magic"), (2, "item")):
        t.do(*[f"tap right {STEP}"] * moves, "tap circle", "30 -")
        t.shot(f"no_{name}")
        t.do("tap cross", "30 -")
        t.shot(f"no_{name}_closed")


def battle_starts(t):
    """The three ways to begin a battle, and the first page with no Pout known."""
    t.do(*LOAD, "300 -")
    for name, moves, known in (("first", 1, b"\xff"), ("lost", 2, b"\xff"), ("no_pout", 0, b"\0")):
        strong(t)
        t.game.write(t.vm + POUTS, known * 8)
        if name == "first":
            t.do("tap down", "tap circle", "200 -")
        for _ in range(12):
            t.do("20 down" if _ % 2 else "20 left", "100 -", "tap circle", "160 -")
            t.shot(f"{name}_way{_}")
            if "m036_009" in t.drawn():
                break
        else:
            raise ValueError("no battle")
        t.do(*[f"tap down {STEP}"] * moves, "tap circle 20 10")
        film(t, f"{name}_", 240, 20)
        if name == "first":
            t.do(*[f"tap right {STEP}"] * 5, "tap circle", "300 -", "tap circle", "200 -")  # run away
        elif name == "lost":
            t.do("300 -", "tap circle", "200 -")


def battle_rare(t):
    """Pouts paid for by the story ("Pout Frenzy"), and the one that calls the monster weak."""
    fight(t)
    t.poke(t.game.u32(0x088E936C) + 0xA48, "B", 1)
    t.do(*[f"tap right {STEP}"] * 2, "tap circle 20 60")
    t.shot("frenzy")
    t.do("tap cross 20 40")
    t.game.write(t.vm + POUTS, struct.pack("<Q", 1 << 42))
    t.poke(t.vm + 0x306AB, "B", 1)  # Elise's dark side: Pouts 38 to 43 are hers alone
    t.do("tap circle 20 60")
    t.shot("wimp_list")
    t.do("tap circle 20 40", "tap circle 10 10")
    for n in range(20):
        t.game.step(20)
        t.shot(f"wimp{n:02d}")
        if "m036_092" in t.shown:
            return
    raise ValueError("the monster is no wimp")


def ending(t, n, taps):
    """The scene that closes chapter n + 1, one shot for each tap (the last one goes on to the credits)."""
    t.do(*LOAD, "tap circle", "120 -", f"warp {scenes.ENDINGS[n]:x}")
    for k in range(taps):
        t.do("tap circle 20 70")
        t.shot(f"{k:03d}")


def stress(t):
    """The largest numbers and the widest names the game can hold, on every page of the menu."""
    t.do(*FIELD)
    strong(t)
    companions(t)
    for member in (0, 1):
        at = t.vm + tour.PARTY + member * tour.MEMBER
        t.poke(at + 0x24, "H", 99)
        t.poke(at + 0x26, "8H", 9999, 9999, 999, 999, 999, 999, 999, 999)
    t.poke(t.vm + PP, "HH", 999, 999)
    t.poke(t.vm + tour.MONEY, "I", 9999999)
    rows = english.read_rows()

    def widest(table, count):
        at = tour.dtbl.FIELDS[table][1][0]
        return sorted(tour.distinct(t.iso, table),
                      key=lambda n: -english.width(rows.get(f"r{table:03d}_{n:03d}_{at:03d}", {"en": ""})["en"]))[:count]

    bag = [*widest(6, 2), *(1000 + n for n in widest(33, 3)), *(2000 + n for n in widest(5, 4)),
           *(4000 + n for n in widest(35, 1))]
    t.inventory(bag)
    t.do("tap triangle", "60 -")
    for page in range(5):
        t.shot(f"menu{page}")
        t.do("tap circle", "60 -")
        t.shot(f"page{page}")
        for k in range(8 if page == 2 else 3):
            t.do(f"tap down {STEP}")
            t.shot(f"page{page}_{k}")
        t.do("tap rtrigger", "40 -")
        t.shot(f"page{page}_other")
        t.do("tap cross", "60 -", f"tap down {STEP}")


def plaza(t, kind=5):
    """The plaza stall of later towns, opened from the item shop: script instructions 45 (goods) and 2E 5 (shop).
    Kind 9 is the small village's inn, which sells items too: six lines."""
    t.do(*TOWN, "20 left", "90 -", "20 left", "90 -", "tap circle", "200 -")
    at = t.game.u32(drive.SCRIPT_BASES) + viewer.SCRATCH
    t.game.write(at, struct.pack("<7I", 0x45, 0, 0x2E, kind, 4, 5, viewer.SCRATCH + 16))
    t.poke(t.game.thread() + 4, "I", at)
    t.do("tap circle 20 180")
    t.shot("menu")
    t.do(f"tap down {STEP}")
    t.shot("exit")
    t.do(f"tap up {STEP}", "tap circle", "60 -")
    t.shot("list")


MEET = 0x0886FD04  # start of a battle: s1 = enemy pack, s0 = monster, out of t0 and t1


def film(t, label, frames, step=6):
    """A shot every `step` frames, for pictures that come without text."""
    for n in range(frames // step):
        t.game.step(step)
        t.shot(f"{label}{n:02d}")


def vixen(t):
    """The Fugue Vixen (monster 109, pack 136): the only model with a sign on it."""
    t.poke(MEET, "II", 0x24110000 | 136, 0x24100000 | 109)  # addiu $s1, $zero, 136; addiu $s0, $zero, 109
    fight(t)
    for turn in range(4):
        refill(t)
        t.do(*[f"tap right {STEP}"] * 4, "tap circle 20 10")
        film(t, f"turn{turn}_", 420)
        until(t, "m036_081")


def hush(t):
    """The Pout that seals magic: its speech bubble."""
    fight(t)
    t.do(f"tap right {STEP}", f"tap right {STEP}", "tap circle 20 40", f"tap down {STEP}", "tap circle 20 40",
         "tap circle 10 10")
    film(t, "hush", 60)
    t.do("640 -")  # her turn over, the enemy is on the screen again
    film(t, "bubble", 120, 20)


def paro_learns(t):
    """Paro repeats spells he heard (one bit each at 0x306B4): the page after a level gained."""
    fight(t)
    companions(t, (1, 2))
    t.poke(t.vm + tour.PARTY + 0x20, "I", 19)
    t.poke(t.vm + 0x306B4, "I", 1 << 9 | 1 << 17)
    t.do("tap circle 20 40", "tap circle 10 10")
    for n in range(40):
        t.game.step(30)
        t.shot(f"win{n:02d}")
        if n > 14:
            t.do("tap circle 10 20")


FIELD_PAGE = 0x088EB38C  # the field's own struct: +0x3C column and row of the cell, +0x84 quest records (r000)
FINDS = 0x2FD5C  # what lies on each cell of the land: u16, 8 a row; 3000 + n is find n of a quest


def gather(t):
    """The page of a quest's find ("Hm..." beside Elise): every quest that asks for finds, then one with none left."""
    t.do(*FIELD)
    page = t.game.u32(FIELD_PAGE)
    column, row = struct.unpack("<hh", t.game.mem(page + 0x3C, 4))
    records = t.game.mem(t.game.u32(page + 0x84), 128 * 50)
    for left in (5, 1):
        for n in english.GATHER if left > 1 else english.GATHER[:1]:
            kind, find = struct.unpack_from("<hh", records, 128 * n + 0x78)
            if kind != 1:
                raise ValueError(f"quest {n} asks for no finds")
            t.poke(t.vm + 0x301B0, "2h", n, left)  # the one quest taken on, and how many it still needs
            t.poke(t.vm + 0x301CC, "h", 1)
            t.poke(t.vm + FINDS + 16 * row + 2 * column, "h", 3000 + find)
            t.do("tap circle 10 80")
            t.shot(f"quest{n:02d}_{left}")
            if "m038_009" not in t.drawn():
                raise ValueError(f"quest {n}: no page")
            t.do("tap circle 10 80")


def companions_heal(t):
    """Menu and healing page with both friends along, each with every spell."""
    t.do(*FIELD)
    companions(t, (1, 2))
    for n in (1, 2):
        t.poke(t.vm + tour.PARTY + n * tour.MEMBER + 0x1C, "I", 0x3FFFFFFF)
    t.do("tap triangle", "60 -")
    t.shot("menu")
    t.do("tap cross", "60 -", "tap cross", "60 -")
    t.shot("heal")
    for n in range(8):
        t.do(f"tap down {STEP}")
        t.shot(f"heal{n}")


def mimic_again(t):
    """The mimicry page of a battle when the slime has a part there already: the old one stands below the new."""
    fight(t, friend=True)
    t.poke(t.vm + tour.PARTY + tour.MEMBER + 0x72, "4h", 127, 93, 39, 125)  # long skills
    until(t, "m036_098", most=20, shots="win")
    t.poke(0x08879528, "I", 0)  # as in mimic(): the page again, for the next part
    battle = t.game.u32(0x088E936C)
    for n in range(4):
        t.shot(f"part{n}")
        t.poke(battle + 0x1C, "I", 0x2F)
        t.poke(battle, "I", 0)
        t.do("90 -")


def pouts_none(t):
    """The Pout command of a battle before Elise knows any."""
    fight(t)
    t.poke(t.vm + 0x306AC, "2I", 0, 0)
    t.do(f"tap right {STEP}", f"tap right {STEP}", "tap circle 20 40")
    for n in range(3):
        t.shot(f"list{n}")
        t.do(f"tap down {STEP}")


def companions(t, who=(1,)):
    """1: Pinky the slime, 2: Paro join (byte +0x10 of a character record)."""
    for n in who:
        t.poke(t.vm + tour.PARTY + n * tour.MEMBER + 0x10, "I", 1)


def readers(t, addr, size, frames, keys=(), most=200, write=False):
    """Count (pc, ra) of the reads (or writes) of a memory range during `frames` frames."""
    ws, seen = t.game.run.ws, collections.Counter()
    ws.call("memory.breakpoint.add", address=addr, size=size, enabled=True, log=False, read=not write, write=write)
    t.game.run.press(set(keys))
    t.game.f += frames
    target = t.game.run.base + round(t.game.f * drive.psp.FRAME_US)
    try:
        while len(seen) < most and sum(seen.values()) < 4 * most:
            status = ws.call("cpu.status")
            if status["us"] >= target - 100:
                break
            if status["stepping"]:
                ws.call("cpu.runUntilTime", us=target)
            t.game.run.wait_stop(target)
            regs = ws.call("cpu.getAllRegs")["categories"][0]
            named = dict(zip(regs["registerNames"], regs["uintValues"]))
            seen[hex(ws.call("cpu.status")["pc"]), hex(named["ra"])] += 1
    finally:
        ws.call("memory.breakpoint.remove", address=addr, size=size)
    return seen


def stacks(t, frames, keys=()):
    """Bytes of each short-lived thread's stack that were never used (0xFF fill), looked at after every frame."""
    seen = {}
    t.game.run.press(set(keys))
    for n in range(frames):
        t.game.f += 1
        t.game.run.run_to(t.game.f)
        if n == 20:
            t.game.run.press(set())
        for thread in t.game.run.ws.call("hle.thread.list")["threads"]:
            if thread["name"] not in ("idle0", "idle1", "user_main", "SceWaveMain"):
                base, size = thread["initialStack"], thread["currentStackSize"]
                raw = t.game.mem(base, size)[16:]
                key = (thread["name"], hex(base), hex(size), hex(thread["entry"]))
                seen[key] = min(len(raw) - len(raw.lstrip(b"\xff")), seen.get(key, size))
    return seen


def inject(t, *words):
    """Run script instructions (u32 words) on the main script thread, then idle. Needs a Viewer."""
    view = viewer.Viewer(t.game)
    code = struct.pack(f"<{len(words)}I", *words)
    code += struct.pack("<III", 4, 5, viewer.SCRATCH + len(code))
    t.game.write(view.at, code)
    t.poke(t.game.thread() + 4, "I", view.at)
    t.do("tap circle 20 20")


def open_page(t, page, bag=(0, 1, 2, 3, 1001, 2001, 2193, 2090, 2270, 2210)):
    """The menu in the field with a companion, the cursor on `page`, then the page."""
    t.do(*FIELD)
    strong(t, bag)
    t.poke(t.vm + tour.PARTY + 0x26, "HH", 1, 902)  # something to heal
    companions(t)
    t.do("tap triangle", "60 -")
    for n in range(page + 1):
        t.shot(f"menu{n}")
        if n < page:
            t.do(f"tap down {STEP}")
    t.do("tap circle", "60 -")
    t.shot("page")


def steps(t, *moves):
    """Shoot after each move."""
    for n, move in enumerate(moves):
        t.do(move, "40 -")
        t.shot(f"{n:02d}_{move.split()[1] if ' ' in move else move}")


def menu_status(t):
    open_page(t, 0)
    steps(t, "tap rtrigger", "tap circle", "tap down 20 40", "tap circle", "tap cross", "tap cross")


def menu_gear(t):
    """Each of the seven slots: its candidates, one put on, one taken off."""
    open_page(t, 1)
    steps(t, "tap rtrigger", "tap rtrigger")
    for slot in range(7):
        t.do("tap circle", "40 -")
        t.shot(f"slot{slot}_list")
        t.do(f"tap down {STEP}")
        t.shot(f"slot{slot}_second")
        t.do("tap circle", "40 -")
        t.shot(f"slot{slot}_chosen")
        t.do(f"tap down {STEP}")


def menu_items(t):
    """Potion on someone, an item thrown away, a worn one that can't be; then an empty bag."""
    open_page(t, 2)
    steps(t, "tap circle", "tap circle", "tap circle", "tap circle", "tap cross", "tap square", "tap circle",
          "tap circle", "tap cross", "tap cross")


def menu_items_kept(t):
    """An important thing and gear: use, throw away."""
    open_page(t, 2, (40, 2060, 60, 81, 4000))
    for n in range(5):
        for button in ("circle", "square"):
            t.do(f"tap {button}", "40 -")
            t.shot(f"item{n}_{button}")
            t.do("tap circle", "40 -")
            t.shot(f"item{n}_{button}_yes")
        t.do(f"tap down {STEP}")


def mimicry_page(t):
    """The slime's page with a part of four monsters: the longest names, then the longest skills."""
    rows = english.read_rows()
    names = sorted(tour.distinct(t.iso, 17), key=lambda n: -english.width(rows.get(f"r017_{n:03d}_000", {"en": ""})["en"]))
    # (head, hands, body, feet): skill row r007 = 4 * monster + (head, body, hands, feet)
    pages = [names[4 * n:4 * n + 4] for n in range(3)] + [(127, 93, 39, 127), (126, 12, 145, 126), (125, 138, 39, 125)]
    t.do(*FIELD)
    companions(t)
    for page, parts in enumerate(pages):
        t.poke(t.vm + tour.PARTY + tour.MEMBER + 0x72, "4h", *parts)
        t.do("tap triangle", "60 -", "tap circle", "60 -", "tap rtrigger", "40 -", "tap circle", "60 -")
        t.shot(f"parts{page}")
        t.do(*["tap cross", "60 -"] * 3)


def menu_magic(t):
    open_page(t, 3)
    steps(t, "tap circle", "tap circle", "tap circle", "tap cross", "tap rtrigger", "tap circle", "tap cross")


def menu_town(t):
    """The menu in a town: items and magic can't be used there."""
    t.do(*TOWN)
    strong(t)
    t.do("tap triangle", "60 -")
    for n in range(4):
        t.shot(f"menu{n}")
        t.do(f"tap down {STEP}")
    t.do(f"tap up {STEP}", "tap circle", "60 -", "tap circle", "40 -")
    t.shot("cast")


def terrains(t):
    """Every kind of ground, with its text, behind the first entry of the Pout "I hate this area!"."""
    t.do(*LOAD, "300 -")
    strong(t)
    cells(t, 5)
    ground = tour.Records(t, 12)
    for n in ground.filled():
        ground.put(5, n)
        t.do("tap cross", "90 -", "tap square", "90 -", "tap circle", "60 -")
        t.shot(f"ground{n:02d}")
        t.do("tap cross", "60 -")


def inn_night(t):
    """Dinner, then a night at the inn, with a save."""
    t.do(*TOWN)
    t.poke(t.vm + tour.MONEY, "I", 99999)
    t.do("20 left", "90 -", "tap circle", "200 -")
    until(t, "m041_012")
    for n in range(4):
        t.shot(f"menu{n}")
        t.do(f"tap down {STEP}")
    t.do("tap circle", "60 -")
    t.shot("food")
    for n in range(4):
        t.do("tap circle", "40 -")
        t.shot(f"meal{n}")
    t.do(f"tap down {STEP}")
    for n in range(20):
        t.do("tap circle", "40 -")
        t.shot(f"night{n}")


def inn_hungry(t):
    """To bed without dinner; then dinner twice, with the Pout that allows it."""
    t.do(*TOWN)
    t.poke(t.vm + tour.MONEY, "I", 99999)
    t.poke(t.vm + PP, "HH", 99, 98)
    t.game.write(t.vm + POUTS, b"\xff" * 8)
    t.do("20 left", "90 -", "tap circle", "200 -")
    until(t, "m041_012")
    t.do(f"tap down {STEP}", "tap circle", "60 -")
    t.shot("no_dinner")
    t.do("tap cross", "60 -", f"tap up {STEP}")
    for n in range(12):
        t.do("tap circle", "60 -")
        t.shot(f"dinner{n:02d}")


def act(t, command, label, pick=0, most=30, only_banner=False):
    """One turn: command `command` (0 attack .. 5 run), entry `pick` of its list. Shoots what the turn writes, or with
    only_banner the first thing alone (t.banner: its rows)."""
    shots = 0
    t.do(*[f"tap right {STEP}"] * command, "tap circle 20 40", *[f"tap down {STEP}"] * pick)
    if 0 < command < 4:
        t.do("tap circle 20 40")
    t.log.take()
    if command < 4:
        t.do("tap circle 10 10")  # the target
    for n in range(most):
        t.game.step(20)
        if t.log.rows:
            if only_banner and shots:
                t.last = t.log.take()
            else:
                t.shot(f"{label}_{n:02d}")
            if not shots:
                t.banner = t.drawn()
            shots += 1
            if {"m036_081", "m036_039", "m036_008"} & t.drawn():
                return


def refill(t):
    """HP, MP and PP back up, so a battle can go on."""
    t.poke(t.vm + tour.PARTY + 0x26, "HHHH", 901, 902, 903, 904)
    t.poke(t.vm + PP, "HH", 99, 98)


STATUS = [1, 5, 7, *range(12, 38)]  # m036 rows drawn after a fighter's name


def battle_status(t):
    """Every "Name: condition" line: the Pout "Hush" silences the enemy, and its message slots show row n instead."""
    fight(t)
    todo = list(STATUS)
    for _ in range(3 * len(STATUS)):  # a turn in which the enemy is still silenced shows no line: try again
        if not todo:
            return
        n = todo.pop(0)
        for slot in (4, 18, 22):
            t.message(36, slot, n)
        refill(t)
        act(t, 2, f"status{n:03d}", pick=1)
        if f"m036_{n:03d}" not in t.shown:
            todo.append(n)
    raise ValueError(f"never shown: {todo}")


def banner_names(iso):
    """Distinct names of every enemy action, skill and spell (r007, r016, r023, r015)."""
    rows, names = english.read_rows(), {}
    for table in (7, 16, 23, 15):
        at = tour.dtbl.FIELDS[table][1][0]
        for n in tour.distinct(iso, table):
            text = rows.get(f"r{table:03d}_{n:03d}_{at:03d}", {}).get("en")
            if text:
                names.setdefault(text, (table, n))
    return names


def banners(t, part, parts=4):
    """Every action name in the banner of a turn: the spell Heal takes each name in turn."""
    names = sorted(banner_names(t.iso).values())[part::parts]
    fight(t)
    heals = [(tour.Records(t, table), n) for table, n in ((15, 0), (16, 4), (16, 41), (23, 15))]  # all called Heal
    for table, n in names:
        for records, heal in heals:
            records.name(heal, tour.record_text(t.iso, table, n)[0])
        refill(t)
        act(t, 1, f"r{table:03d}_{n:03d}", only_banner=True)
        if not any(f"r{table:03d}_{n:03d}_" in key for key in t.banner):
            t.problems.append(f"r{table:03d}_{n:03d}: not in the banner")


CELLS = 0x2E45C  # field cells: place * 0x60 + row * 12 + column
DUNGEON = 0x32   # cell values from here on are dungeon entrances


def cells(t, value, place=0):
    t.poke(t.vm + CELLS + place * 0x60 + 48, "B", 2)  # the gate down stays where it is
    for row in range(4):
        t.poke(t.vm + CELLS + place * 0x60 + row * 12, "3B", *[value] * 3)


def field_messages(t):
    """Every line the field can answer with, in the box of "You find nothing."."""
    t.do(*LOAD, "300 -")
    strong(t)
    cells(t, 5)
    t.do("tap cross", "90 -")
    for n in [8, 5, 9, 15, *range(19, 30), 36, 52, 53]:
        t.message(38, 8, n)
        t.do("tap circle", "60 -")
        t.shot(f"message{n:02d}")
        t.do("tap circle", "40 -")


def field_pout(t, n):
    """Pout `n` of the field used for real: its own menu, the question and the answer."""
    t.do(*LOAD, "300 -")
    strong(t)
    cells(t, 5)
    t.poke(t.vm + 0x301B0, "4h", 0, 3, 1, 2)
    t.poke(t.vm + 0x301CC, "h", 2)
    t.poke(t.vm + PP, "HH", 199, 199)
    t.do("tap cross", "90 -", "tap square", "90 -", *[f"tap down {STEP}"] * n)
    t.shot("list")
    for k in range(4):
        t.do("tap circle", "30 -")
        t.shot(f"step{k}")
        t.do("60 -")
        t.shot(f"step{k}_later")


def enter_dungeon(t):
    t.do(*LOAD, "300 -")
    strong(t, [0, 1, 2, 3, 1001, 2001, 4000])
    cells(t, DUNGEON)
    t.do("tap cross", "90 -", "tap circle", "120 -")


def dungeon(t):
    """The way in, every question, floor name and message, map mode, Pouts and healing."""
    enter_dungeon(t)
    t.shot("enter")
    t.do("tap circle", "200 -")
    t.shot("arrive")
    t.do("tap circle", "tap circle", "90 -")
    t.shot("floor")
    for key, label in (("rtrigger", "map"), ("square", "pouts"), ("cross", "heal"), ("triangle", "menu")):
        t.do(f"tap {key}", "90 -")
        t.shot(label)
        t.do("tap cross", "90 -")
    for n in [*range(0, 9), *range(11, 16), *range(28, 36)]:
        t.message(39, 8, n)
        t.do("tap ltrigger", "60 -")
        t.shot(f"message{n:02d}")
        t.do("tap cross", "60 -")


def floors(t):
    """Each floor name, on arrival."""
    for n in range(18, 28):
        if n == 18:
            enter_dungeon(t)
        t.message(39, 18, n)
        t.do("tap circle", "240 -", "tap circle", "tap circle", "90 -")
        t.shot(f"floor{n}")
        t.do("tap ltrigger", "60 -", "tap circle", "240 -", "tap circle", "120 -")
        t.shot(f"again{n}")


def tips(t):
    """The loading screen's bubble with each of its 16 lines, held over the idle map (as measure.py does it): real
    loads take a few frames here."""
    t.do(*MAP)
    pc, old = 0x088218DC, t.game.mem(0x088218DC, 16)
    t.poke(0x08821938, "I", 0)  # the map's own HUD does not stop the bubble
    for n in range(16):
        for slot in range(16):  # the picker takes a slot at random
            t.message(44, slot, n)
        t.poke(pc, "4I", 0x0C000000 | 0x088217D0 >> 2, 0, 0x10000009, 0)  # run the picker
        t.game.step(3)
        t.poke(pc, "II", 0x1000000B, 0)  # then keep what it picked
        t.game.step(90)
        t.shot(f"tip{n:02d}")
        if f"m044_{n:03d}" not in t.drawn():
            raise ValueError(f"loading line {n} not drawn")
        t.game.write(pc, old)
        t.game.step(30)


def travel(t, land):
    inject(t, 0x3A, 20, 4, 0x3E, land, 0x30, 0x3A, 0, 4)
    t.game.step(180)


def lands(t, land):
    """The world map of one land, and every place name behind its first place."""
    travel(t, land)
    t.shot("map")
    t.do("tap circle", "60 -")
    t.shot("ask")
    t.do("tap cross", "60 -")
    places, first = tour.Records(t, 34), {1: 0, 2: 11, 3: 22, 4: 33}[land]
    for n in [n for n in places.filled() if first <= n < first + 11]:
        for slot in range(first, first + 11):
            places.put(slot, n)
        t.do(f"tap left {STEP}", f"tap right {STEP}", "tap circle", "60 -")
        t.shot(f"place{n:02d}")
        t.do("tap cross", "60 -")
        t.shot(f"label{n:02d}")


def town_quests(t, part):
    """Town quests in the list, seven at a time, each opened."""
    ids = tour.distinct(t.iso, 0)
    ids = ids[part * 24:(part + 1) * 24]
    t.do(*FIELD)
    for start in range(0, len(ids), 7):
        group = ids[start:start + 7]
        t.poke(t.vm + 0x301B0, f"{2 * len(group)}h", *[v for n in group for v in (n, 3)])
        t.poke(t.vm + 0x301CC, "h", len(group))
        t.do("tap rtrigger", "90 -")
        for n in group:
            t.shot(f"quest{n:03d}")
            t.do(f"tap down {STEP}")
        t.do("tap cross", "60 -")


def quest_items(t):
    """The names of quest items (r025) in the bag's list."""
    names = tour.distinct(t.iso, 25)
    t.do(*MAP)
    t.inventory(range(8))
    items = tour.Records(t, 6)
    for start in range(0, len(names), 8):
        for target, source in enumerate(names[start:start + 8]):
            items.name(target, tour.record_text(t.iso, 25, source)[0])
        t.do("tap triangle", "60 -", "tap down", "tap down", "tap circle", "60 -")
        t.shot(f"items{start:02d}")
        t.do("tap cross", "60 -", "tap cross", "60 -")


def save_menu(t):
    """System page: save, load, delete, and every message of the save code in the question's place."""
    t.do(*MAP, "tap triangle", "60 -", *[f"tap down {STEP}"] * 5, "tap circle", "60 -")
    for n in range(3):
        t.shot(f"system{n}")
        t.do("tap circle", "120 -")
        t.shot(f"open{n}")
        t.do("tap cross", "120 -", f"tap down {STEP}")


def battle_end(t):
    """Win with a level gained."""
    fight(t)
    t.poke(t.vm + tour.PARTY + 0x20, "I", 19)
    t.do("tap circle 20 40")
    t.log.take()
    t.do("tap circle 10 10")
    for n in range(60):
        t.game.step(30)
        t.shot(f"win{n:02d}")
        if n > 14:
            t.do("tap circle 10 20")
        if "m040_000" in t.drawn():
            break


def battle_lose(t):
    """The party falls: game over, then the choice of a penalty."""
    fight(t, hp=1, until_row="m036_006", most=20)
    for n in range(4):
        t.shot(f"penalty{n}")
        t.do(f"tap down {STEP}")
    t.do("tap circle", "60 -")
    t.shot("picked")


def battle_run(t):
    fight(t)
    t.do(*[f"tap right {STEP}"] * 5, "tap circle 20 10")
    for n in range(12):
        t.game.step(30)
        t.shot(f"run{n:02d}")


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
        monsters.put(128, record)  # the first name of the last page is monster 128
        t.do("tap triangle 20 20", "tap triangle 20 30")
        t.shot(f"text{record}")


def bag(t, part):
    """The items menu with every item, weapon, piece of gear and ingredient, each opened."""
    ids = [kind + record for table, kind in ((6, 0), (33, 1000), (5, 2000), (35, 4000))
           for record in tour.distinct(t.iso, table)]
    ids = ids[part * 80:(part + 1) * 80]
    t.do(*MAP)
    for start in range(0, len(ids), 10):  # the list shows ten things at most
        t.inventory(ids[start:start + 10])
        t.do("tap triangle", "60 -", "tap down", "tap down", "tap circle", "60 -")
        entries(t, f"item{start // 10}_", len(ids[start:start + 10]))
        t.do("tap cross", "60 -", "tap cross", "60 -")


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


def shops_party(t):
    """What towns show only with every Pout known and a friend along: seconds at the inn, whose gear a purchase is."""
    t.do(*INN)
    t.game.write(t.vm + POUTS, b"\xff" * 8)
    t.do("tap circle", "90 -", "tap circle", "60 -", "tap circle")
    for n in range(24):
        t.do("40 -")
        t.shot(f"meal{n:02d}")
        if "m041_092" in t.shown:
            break
        t.do("tap circle")
    t.do(*["tap cross", "90 -"] * 4)
    t.shot("map")
    companions(t)
    t.poke(t.vm + tour.MONEY, "I", 99999)
    t.do("20 right", "90 -", "20 down", "90 -", "tap circle", "200 -")
    until(t, "m041_000")
    t.do("tap circle", "60 -")
    t.shot("weapons")
    t.do("tap rtrigger", "40 -")
    t.shot("weapons_r")


def gate(t):
    """The town gate's "Go Outside" (a third choice where the road goes on) in the place of "Stay Here"."""
    t.do(*LOAD, "300 -")
    t.message(38, 2, 1)
    t.do("tap down", "tap circle", "200 -", "20 down", "100 -")
    t.log.take()
    until(t, "m038_044")  # her talk, then the button hints
    t.do("100 -")
    t.do("20 up", "200 -", "tap circle", "100 -")
    t.shot("gate")
    if "m038_001" not in t.shown:
        raise ValueError("no gate")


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


def quests_done(t):
    """Both quest lists with nothing left to do: town quests with count 0, personal quests with status 3 and 4."""
    t.do(*FIELD)
    t.poke(t.vm + 0x301B0, "4h", 0, 0, 1, 0)
    t.poke(t.vm + 0x301CC, "h", 2)
    t.poke(t.vm + QUESTS, "20h", *[3, 4] * 10)
    t.do("tap rtrigger", "90 -")
    t.shot("town")
    t.do(f"tap right {STEP}")
    t.shot("personal")
    t.do(*["tap cross", "60 -"], "tap triangle", "60 -", *[f"tap down {STEP}"] * 4, "tap circle", "90 -")
    t.shot("menu_town")
    t.do(f"tap right {STEP}")
    t.shot("menu_personal")
    t.do(f"tap down {STEP}")
    t.shot("menu_personal1")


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
    names = {**globals(), "t": t}
    lines = (drive.ROOT / "work/qa/probe.txt").read_text(encoding="utf-8").splitlines()
    for line in lines:
        word, _, rest = line.partition(" ")
        if word == "shot":
            t.shot(rest)
        elif word == "py":
            exec(rest, names)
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
    slots = {key: slot for key, slot in SLOTS.items() if key in rows and rows[key]["en"]}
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


SCRATCH = {"probe"}  # for finding routes: not part of the tour
SCENES = {
    "probe": ("field", probe),
    **{f"banners{n}": ("field", functools.partial(banners, part=n)) for n in range(4)},
    **{f"land{n}": ("world", functools.partial(lands, land=n)) for n in range(1, 5)},
    **{f"town_quests{n}": ("field", functools.partial(town_quests, part=n)) for n in range(2)},
    "field_messages": ("field", field_messages),
    **{f"field_pout{n}": ("field", functools.partial(field_pout, n=n)) for n in range(7)},
    "dungeon": ("field", dungeon),
    "floors": ("field", floors),
    "tips": ("field", tips),
    "quest_items": ("world", quest_items),
    "save_menu": ("world", save_menu),
    "battle_status": ("field", battle_status),
    "battle_end": ("field", battle_end),
    "battle_lose": ("field", battle_lose),
    "battle_run": ("field", battle_run),
    "mimic": ("field", mimic),
    "menu_status": ("field", menu_status),
    "menu_gear": ("field", menu_gear),
    "menu_items": ("field", menu_items),
    "menu_items_kept": ("field", menu_items_kept),
    "mimicry_page": ("field", mimicry_page),
    "battle_starts": ("field", battle_starts),
    "battle_rare": ("field", battle_rare),
    "quests_done": ("field", quests_done),
    "shops_party": ("field", shops_party),
    "gate": ("field", gate),
    "vixen": ("field", vixen),
    "hush": ("field", hush),
    "paro_learns": ("field", paro_learns),
    "gather": ("field", gather),
    "companions_heal": ("field", companions_heal),
    "mimic_again": ("field", mimic_again),
    "pouts_none": ("field", pouts_none),
    "village_inn": ("field", functools.partial(plaza, kind=9)),
    "menu_magic": ("field", menu_magic),
    "menu_town": ("field", menu_town),
    "terrains": ("field", terrains),
    "shop_refusals": ("field", shop_refusals),
    "shop_lines": ("field", shop_lines),
    "inn_night": ("field", inn_night),
    "inn_hungry": ("field", inn_hungry),
    "item_shop": ("field", functools.partial(shop, steps=["20 left", "90 -", "20 left", "90 -"], menu="m041_006",
                                             name="item")),
    "battle_menus": ("field", battle_menus),
    "battle_empty": ("field", battle_empty),
    **{f"ending{n + 1}": ("world", functools.partial(ending, n=n, taps=taps))
       for n, taps in enumerate((100, 120, 120, 150))},
    "stress": ("field", stress),
    "plaza": ("field", plaza),
    "arms_shop": ("field", functools.partial(shop, steps=["20 down", "90 -"], menu="m041_000", name="arms")),
    **{f"events{n:02d}": ("world", functools.partial(event_part, n=n)) for n in range(EVENT_PARTS)},
    "bestiary":("field", bestiary),
    "catalog": ("field", catalog),
    "spells": ("world", spells),
    "pouts": ("field", pouts),
    "food": ("field", food),
    "quests": ("field", quests),
    **{f"bag{n}": ("world", functools.partial(bag, part=n)) for n in range(6)},
}
