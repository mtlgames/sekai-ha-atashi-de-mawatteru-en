"""Map logical IDs to the actual windows. Keep this independent of the text of a translation."""
import re
from functools import cache

import rls


@cache
def styles():
    return {f"s{name[:3]}_{off:05X}": ins.args[0][1]
            for name, script in rls.load_all().items()
            for ins, _, off, _ in script.strings() if ins.op == 0x25}


def message_group(bank, i):
    if bank == 36:
        if 81 <= i <= 86:
            return "battle_help"
        if 87 <= i <= 91 or 94 <= i <= 99 or 101 <= i <= 108:
            return "battle_label"
        if i in (1, 2, 4, 5, 7, 12, 40, 41, 92, 100, 109) or 13 <= i <= 37:
            return "battle_suffix"
        return "battle_log"
    if bank == 37:
        if i <= 31:
            return "menu" if i % 5 == 0 else "help"
        if i < 41:
            return "system" if i % 2 else "help"
        if i in (105, 106, 107):
            return "unit"
        if i in (41, 42, 43, 53, 54):
            return "vital"
        if 44 <= i <= 52 or i in (99, 100, 101, 102, 103):
            return "stat"
        if 59 <= i <= 65:
            return "gear_slot"
        if i in (56, 57, 84):
            return "owner"
        if i in (78, 79):
            return "quest_header"
        if i in (80, 81, 82, 98, 104):
            return "list_label"
        if i in (86, 87):
            return "yesno"
        if 88 <= i <= 97 or i in (109, 110):
            return "buttons"
        if i in (68, 75, 76, 83):
            return "prompt"
        return "help"
    if bank == 38:
        if i in (0, 1, 2, 4):
            return "gate"
        if i in (30, 31, 32):
            return "vital"
        if i in (37, 38):
            return "yesno"
        if i in (46, 47):
            return "shoulder"
        if 39 <= i <= 50:
            return "buttons"
        if i == 51:
            return "unit"
        if i in (10, 11, 12, 13, 33, 54, 57):
            return "list_label"
        if i in (14, 35):
            return "quest_header"
        if i == 16:
            return "owner"
        if i in (3, 17, 18, 52, 53):
            return "prompt"
        return "help"
    if bank == 39:
        if i in (9, 10):
            return "yesno"
        if i in (16, 17):
            return "buttons"
        if 18 <= i <= 27:
            return "location"
        return "prompt" if i <= 8 else "help"
    if bank == 40:
        return "list_label" if i in (27, 32, 33) else "prompt"
    if bank == 41:
        if i < 28 or i in (90, 91):
            return "help" if i % 2 else "shop_command"
        if i in (47, 48):
            return "yesno"
        if 49 <= i <= 60 or i in (84, 88):
            return "buttons"
        if i in (70, 71, 72):
            return "unit"
        if 67 <= i <= 69:
            return "list_label"
        if 61 <= i <= 66 or 73 <= i <= 83:
            return "stat"
        return "shop_prompt"
    if bank == 42:
        if i < 4:
            return "location"
        if i in (5, 6):
            return "yesno"
        return "buttons" if i in (7, 8, 9, 13, 14, 15) else "prompt"
    if bank == 43:
        if i in (25, 26, 27):
            return "buttons"
        if i in (29, 31):
            return "unit"
        return "catalog" if i <= 28 else "stat"
    return {44: "loading", 45: "title"}[bank]


RECORDS = {
    "r000_name": ("quest",), "r000_counter": ("list_label",),
    "r000_description": ("quest_detail",),
    "r002_name": ("dish",), "r002_description": ("food_detail",),
    "r007_name": ("action",), "r012_name": ("ability",), "r012_description": ("ability_detail",),
    "r014_name": ("ability",), "r014_description": ("ability_detail",),
    "r015_name": ("spell",), "r015_description": ("help",),
    "r016_name": ("action",), "r017_name": ("monster", "bestiary"),
    "r018_description": ("monster_detail",), "r023_name": ("action",),
    "r024_name": ("quest",), "r024_source": ("quest_source",), "r024_description": ("quest_detail",),
    "r025_name": ("inventory",), "r034_name": ("town",), "r034_short": ("location",),
}
for table in ("r005", "r006", "r033", "r035"):
    gear = table in ("r005", "r033")
    RECORDS[table + "_name"] = ("inventory", "catalog_item") + (("equipment",) if gear else ())
    RECORDS[table + "_description"] = ("item_detail", "catalog_detail", "help")


def groups(key, box, jp):
    if box == "dialogue":
        style = styles()[key]
        if style == 1:
            return ("speaker", "dialogue") if "%n" in jp else ("plain",)
        return ({3: "dungeon", 7: "narration"}[style],)
    if box == "r014_description" and int(key[5:8]) >= 28:  # battle Pouts: one line above the battle buttons
        return ("battle_help",)
    if key.startswith("r"):
        return RECORDS[box]
    if key.startswith("m"):
        return (message_group(int(key[1:4]), int(key[5:])),)
    if box == "save":
        return ("save_info" if key in ("e0E7530", "e0E754C", "e0E755C") else "save_error",)
    return (box,)


def visible(text, group):
    if group == "speaker":
        names = re.findall(r"%n(.*?)%X0108", text)
        text = "\\".join(names)
    text = re.sub(r"%n.*?%X0108", "", text)
    text = re.sub(r"%X\d{4}|%[CTw]\d{3}", "", text)
    text = re.sub(r"%s\d{3}", "Ｗ" * 5, text)
    text = re.sub(r"%0?2d", "99", text).replace("%d", "999").replace("%s", "9999 KB")
    return text.replace("{cr}", "").replace("{lf}", "\\").replace("[FE]", " ").replace("\\", "\n")
