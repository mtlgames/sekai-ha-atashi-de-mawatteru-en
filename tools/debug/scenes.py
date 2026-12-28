"""The debug tool's scene list: every scene is reached from a cold boot by drive.py commands.

Stages run in order (a later stage needs the save an earlier one writes); scenes of a stage run in parallel.
SCENES = {name: (stage, save it boots with, commands)}; KEEP = {scene: save it leaves behind for later stages}.
The proof of a scene is its last screen, compared with tools/debug/proofs.tsv."""

LOAD = ["route tools/routes/load.txt"]                      # -> world map, "enter the town?" prompt open
MAP = LOAD + ["tap cross", "tap cross", "tap circle", "tap cross", "tap cross", "120 -"]    # -> plain world map
MENU = MAP + ["tap triangle", "60 -"]                       # status, equip, items, magic, quest, system
NEW = ["route tools/routes/newgame.txt"]
FIELD = LOAD + ["300 -"]                                    # field save: south gate, "enter the town?" menu
TOWN = LOAD + ["route tools/routes/town.txt"]               # -> Grass Town map
WARP = LOAD + ["tap circle 20 120"]                         # a location message is open: the script thread runs


def circles(n):
    return ["tap circle"] * n


def entry(index):
    """Open entry `index` (0-based) of the field menu."""
    return MENU + ["tap down"] * index + ["tap circle", "60 -"]


def ending(offset, taps):
    return LOAD + ["tap circle", "120 -", f"warp {offset:x}", f"mash {taps}"]


# the four chapter endings start here in 004_world_map.rls; the first three open the next region
ENDINGS = [0x8240, 0xADF8, 0xDE30, 0x111A0]

SCENES = {
    "new_game_save": (0, None, NEW + ["mash 400", "tap circle", "tap cross", "tap circle", "tap circle", "tap cross",
                                      "tap cross", "240 -", "tap triangle", "60 -"] + ["tap down"] * 5 +
                      ["tap circle", "60 -", "tap circle", "90 -", "tap circle", "300 -"]),
    "field_save": (1, "world", LOAD + ["tap cross", "tap cross", "tap circle", "tap cross", "tap cross", "120 -",
                                       "20 left", "120 -", "tap circle", "tap circle", "240 -"] + circles(62) +
                   ["200 -", "tap triangle", "90 -", "tap up", "tap circle", "90 -", "tap circle", "90 -",
                    "tap circle", "90 -", "tap left", "tap circle", "300 -"]),

    "title": (2, None, ["300 -", "6 start", "600 -"]),
    "prologue": (2, None, NEW),
    "title_load": (2, "world", ["300 -", "6 start", "294 -", "300 -", "6 start", "300 -", "30 down", "60 -",
                                "30 circle", "120 -"]),
    "world_map": (2, "world", MAP),
    "location_message": (2, "world", WARP),
    "menu": (2, "world", MENU),
    "menu_status": (2, "world", entry(0)),
    "menu_equip": (2, "world", entry(1)),
    "menu_items": (2, "world", entry(2)),
    "menu_magic": (2, "world", entry(3)),
    "menu_quest": (2, "world", entry(4)),
    "menu_system": (2, "world", entry(5)),
    "menu_save": (2, "world", entry(5) + ["tap circle", "60 -"]),
    "menu_load": (2, "world", entry(5) + ["tap down", "tap circle", "60 -"]),
    "town_arrival": (2, "world", MAP + ["20 left", "120 -", "tap circle", "tap circle", "240 -"]),

    "field_gate": (2, "field", FIELD),
    "field_view": (2, "field", FIELD + ["tap cross", "90 -"]),
    "field_heal": (2, "field", FIELD + ["tap cross", "90 -", "tap cross", "90 -"]),
    "field_return": (2, "field", FIELD + ["tap cross", "90 -", "tap ltrigger", "200 -"]),
    "quest_board": (2, "field", FIELD + ["tap cross", "90 -", "tap rtrigger", "200 -"]),
    "battle": (2, "field", FIELD + ["tap down", "tap circle", "200 -"] +
               ["20 down", "100 -", "tap circle", "100 -"] * 7),
    "town_map": (2, "field", TOWN),
    "weapon_shop": (2, "field", TOWN + ["20 down", "90 -", "tap circle", "200 -"]),
    "inn_menu": (2, "field", TOWN + ["20 left", "90 -", "tap circle", "200 -", "tap circle", "90 -"]),
    "inn_food": (2, "field", TOWN + ["20 left", "90 -", "tap circle", "200 -", "tap circle", "90 -", "tap circle",
                                     "90 -"]),
    "bestiary": (2, "field", TOWN + ["20 left", "90 -", "tap circle", "200 -", "tap circle", "90 -", "tap down",
                                     "tap down", "tap circle", "120 -"]),

    "ending1": (2, "world", ending(ENDINGS[0], 3)),
    "chapter2_desert": (2, "world", ending(ENDINGS[0], 130) + ["tap circle 20 120", "tap circle 20 120"]),
    "chapter3_snow": (2, "world", ending(ENDINGS[1], 130)),
    "chapter4": (2, "world", ending(ENDINGS[2], 130)),
    "final_ending": (2, "world", ending(ENDINGS[3], 40)),
    "credits": (2, "world", ending(ENDINGS[3], 0) + ["tap circle 20 100"] * 76),
}

KEEP = {"new_game_save": "world", "field_save": "field"}
