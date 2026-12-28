"""Cold-boot marker shots. Run after regen.py and build.py --marker."""
import argparse
import struct
from concurrent.futures import ThreadPoolExecutor

import drive
import scenes
import viewer
import build
import marker
import rls
import fontbin

OUT = marker.QA / "tour"
TOWN = scenes.TOWN
INN = TOWN + ["20 left", "90 -", "tap circle", "200 -", "tap circle", "90 -"]
BUY = TOWN + ["20 down", "90 -", "tap circle", "200 -"] + ["tap circle"] * 5
MORE = {
    "menu": ["tap circle", "shot status", "tap cross", "tap down", "tap circle", "shot equip",
             "tap circle", "shot equip_list", "tap cross", "tap cross", "tap down", "tap circle",
             "shot items", "tap circle", "shot item_detail", "tap cross", "tap cross", "tap down",
             "tap circle", "shot magic", "tap cross", "tap down", "tap circle", "shot quest",
             "tap cross", "tap down", "tap circle", "shot system", "tap circle", "90 -", "shot save"],
    "field_gate": ["tap cross", "90 -", "shot field", "tap square", "90 -", "shot square",
                   "tap cross", "90 -", "shot heal"],
    "quest_board": ["tap right", "shot next", "tap circle", "shot detail"],
    "battle": ["tap circle", "shot start", "tap right", "shot right", "tap right", "shot command", "tap circle", "shot list",
               "tap cross", "tap left", "tap left", "tap circle", "shot attack", "tap circle",
               "shot fight", "120 -", "shot fight2", "120 -", "shot fight3"],
    "inn_food": ["tap circle", "shot confirm"],
    "bestiary": ["tap circle", "shot list", "tap circle", "shot page", "tap right", "shot next"],
    "buy": ["tap circle", "shot list", "tap circle", "shot confirm", "tap cross",
            "tap cross", "tap down", "tap circle", "shot armor"],
    "catalog": ["tap down", "tap circle", "shot list", "tap circle", "shot page", "tap circle", "shot item"],
    "known": ["tap circle", "shot page", "tap triangle", "90 -", "shot detail",
              "tap circle", "shot details"],
    "goods": ["tap down", "shot second", "tap circle", "shot info"],
    "personal": ["tap right", "shot source", "tap down", "shot second"],
    "spells": ["tap down", "shot second", "tap rtrigger", "shot next"],
    "fresh": scenes.MAP[1:] + ["shot map", "tap triangle", "60 -", "shot menu",
              "tap circle", "90 -", "shot status", "tap cross", "tap up", "tap circle",
              "90 -", "shot system", "tap circle", "90 -", "shot save",
              "tap circle", "300 -", "shot written", "tap circle", "240 -", "tap circle",
              "120 -", "shot info", "tap cross", "200 -", "tap circle", "120 -",
              "tap circle", "120 -", "shot reopen"],
}
ROUTES = dict(scenes.SCENES, buy=(2, "field", BUY), catalog=(2, "field", INN + ["tap down"] * 2 +
              ["tap circle", "120 -"]), viewer=(2, "world", []), fresh=(2, None, scenes.NEW + ["mash 200"]),
              known=(2, "field", scenes.SCENES["bestiary"][2] + ["tap circle", "120 -"]),
              goods=(2, "field", scenes.SCENES["bestiary"][2] + ["tap down", "tap circle", "tap circle"]),
              personal=scenes.SCENES["quest_board"], spells=scenes.SCENES["menu_magic"],
              error=(2, "world", []), loading=(2, "world", scenes.MAP))
DEFAULT = ["viewer", *MORE, "field_return", "prologue", "location_message", "error", "loading"]


def show(game):
    view = viewer.Viewer(game)
    font = fontbin.Font()

    def fill(text, px):
        # Hit the requested advance exactly, including the period at the edge.
        for w in range(px // 15, -1, -1):
            for a in range(5):
                line = text + "W" * w + "a" * a
                rest = px - font.width(line)
                if rest >= 0 and rest % 5 == 0:
                    return line + "." * (rest // 5)
        raise ValueError(text)

    samples = [
        ("digits", 1, "%X0004 !\"#$％&'()*+,-./0123456789:;<=>?@"),
        ("upper", 1, "%X0004ABCDEFGHIJKLMNOPQRSTUVWXYZ[＼]^_"),
        ("lower", 1, "%X0004abcdefghijklmnopqrstuvwxyz" + chr(96) + "{|}~  end"),
        ("portrait", 1, "%X0004%n" + fill("(50D) Mia", 100) + "%X0108" +
         fill("(50D) The quick brown fox jumps.", 348)),
        ("plain", 1, "%X0004" + fill("(50D) The quick brown fox jumps.", 348)),
        ("dungeon", 3, fill("(2YK) The quick", 208)),
        ("narration", 7, fill("(4XY) The quick brown fox jumps.", 432)),
        ("pages", 1, "\\".join("%X0108" + fill(f"Line {i} The quick brown fox", 348) for i in range(1, 7))),
    ]
    for name, style, line in samples:
        msg = rls.Instr(0, 0x25, [(rls.W, style)])
        rendered = view.show(msg, [line.encode("cp932")])
        if rendered != line:
            raise ValueError((name, rendered, line))
        game.step(360 if style == 7 else 90)
        game.shot(name)
        if name == "pages":
            game.tap("circle", 20, 200)
            game.shot("page2")
    view.show(rls.Instr(0, 0x26, []), [fill("(50E) Pick", 156).encode(), b"(50F) Pick me", b"(50H) Pick me"])
    game.shot("choice")


def capture(name):
    _, save, commands = ROUTES[name]
    sav = drive.ROOT / "work/saves" / save / viewer.SAVE.name if save else None
    game = drive.Game(OUT / name, build.OUT, sav)
    try:
        if name == "viewer":
            show(game)
        elif name == "error":
            # Exercise the game's own load-error display with a disposable copy
            # of a valid save. Change the UI result in RAM before opening Load.
            game.step(300)
            if game.u32(0x0889B36C) != 0x00003021:
                raise ValueError("unexpected load UI")
            game.write(0x0889B36C, struct.pack("<I", 0x2406FFFF))
            route = (drive.ROOT / "tools/routes/load.txt").read_text(encoding="utf8")
            game.route(route.split("300 -", 1)[1])
            game.shot("error")
        elif name == "loading":
            for command in commands:
                game.command(command)
            # A fast device skips the tip. Run the game's own picker (bank 44)
            # once, then skip the reset while the overlay draws at x24,y214.
            pc = 0x088218DC
            skip = struct.pack("<II", 0x1000000B, 0)
            # The idle map has a field HUD active. Let the tip draw over it.
            game.write(0x08821938, bytes(4))
            game.write(pc, struct.pack("<II", 0x0C000000 | (0x088217D0 >> 2), 0) +
                       struct.pack("<II", 0x10000009, 0))
            game.step(3)
            game.write(pc, skip)
            game.step(16)
            game.shot("start")
            game.step(74)
            if game.u32(0x08927E88) != 1:
                raise ValueError("loading overlay did not start")
            game.shot("loading")
        else:
            for command in commands:
                game.command(command)
                # 0x0889e718 checks the monster discovery flags. No save after changing them.
                if name == "known" and command == "route tools/routes/load.txt":
                    game.write(game.u32(drive.VM_GLOBAL) + 0x306D8, b"\xff" * 19)
                if name == "personal" and command == "route tools/routes/load.txt":
                    # 0x08853ee8 checks quest status >= 2 before showing the requester.
                    base = game.u32(drive.VM_GLOBAL)
                    game.write(base + 0x30188, struct.pack("<hh", 2, 2))
                if name == "spells" and command == "route tools/routes/load.txt":
                    # Populate the list by supplying all bits to the learned-spell mask test.
                    if game.u32(0x0884F444) != 0x8E46001C:
                        raise ValueError("unexpected spell list code")
                    game.write(0x0884F444, struct.pack("<I", 0x2406FFFF))
            if name == "goods":
                # 0x0889fc74 tests the bit array for the selected catalog category.
                table = game.u32(0x088EB7A4)
                flags = game.u32(table + 0x28)
                if not 0x08800000 <= flags < 0x09FFFFF0:
                    raise ValueError(hex(flags))
                game.write(flags, b"\xff" * 12)
                game.step(60)
            game.shot(name)
            for command in MORE.get(name, []):
                game.command(command)
        print("captured", name, flush=True)
    finally:
        game.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--jobs", type=int, default=3)
    args = ap.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(capture, args.scenes or DEFAULT))
