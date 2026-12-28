"""Phase 6. English layout, string tokens and the batch checks, on this game's own rows."""
import re
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import english
import extract
import strtokens

ROWS = english.read_rows()
TALK = ROWS["s003_07228"]


def lines(row, en):
    return english.compose(row, en).split("\\")


def test_dialogue_keeps_tail_and_wraps():
    text = lines(TALK, "[Elise] " + "word " * 30)
    assert text[0].startswith("%C006%X0004%nElise%C000%X0108word")
    assert all(english.width(line.split("%X0108")[-1]) <= 348 for line in text)
    tail = len(TALK["jp"]) - len(TALK["jp"].rstrip("\\"))
    assert english.compose(TALK, "[Elise] Hi.").endswith("Hi." + "\\" * tail)


def test_wide_names():
    assert "%X0004%nActing Mayor%C000%X0" in lines(TALK, "[Acting Mayor] Hi.")[0]
    assert english.column("Acting Mayor") > 108
    first = lines(TALK, "[Pinky the Mimic Slime] Hi.")
    assert first[0].endswith("%X0108") and first[1] == "Hi."


def test_short_speech_stays_on_one_page():
    shown = english.pages(TALK, "[Elise] One. [Mister] " + "word " * 18)
    assert len(shown) == 6  # one line, two blank ones, then the three-line speech
    start = next(i for i, (name, _) in enumerate(shown) if name == "Mister")
    assert start % english.PAGE == 0


def test_labels_are_condensed_only_as_far_as_needed():
    slot = ROWS["m037_059"]  # the 40 px gear slot
    ring, shield, weapon = (english.fitted(t, slot) for t in ("Ring", "Shield", "Weapon"))
    assert ring == "Ring" and shield == english.narrow("Shield")
    assert weapon == english.narrow("Weapon", english.TIGHT) and english.width(weapon) <= 40


def test_codes_take_three_digits():
    assert english.CONTROL.sub("", "%w03015 years") == "15 years"
    assert batches.TOKEN.findall("%w03015 of %s000") == ["%w030", "%s000"]


def test_token_pool_round_trip():
    font = english.fontbin.Font()
    pool = strtokens.Pool(english.width)
    token = pool.token("Pointy Blizzard Hat")
    assert pool.token("Pointy Blizzard Hat") == token and token != pool.token("Club")
    data = pool.write(english.with_condensed(font))
    at, = struct.unpack_from("<I", data, 0x44 + 4 * ord(token))
    raw = data[at + 4:at + 4 + 2 * 20].decode("utf-16le")
    assert raw.split("\0")[0] == "Pointy Blizzard Hat"
    assert struct.unpack_from("<I", data, at)[0] == english.width("Pointy Blizzard Hat")
    with pytest.raises(ValueError):
        pool.token("")


def test_hooks_assemble_in_free_space():
    elf = next(data for paths, data, _ in extract.sources() if extract.ELF in paths)
    patched = strtokens.patch_elf(elf)
    changed = {i & ~3 for i, (a, b) in enumerate(zip(elf, patched)) if a != b}
    cave = range(strtokens.CAVE - strtokens.BASE, strtokens.CAVE_END - strtokens.BASE)
    entries = {v[0] - strtokens.BASE + n for v in (*strtokens.HOOKS.values(), strtokens.WRAP) for n in (0, 4)}
    entries |= {address - strtokens.BASE for address in strtokens.SINGLE}
    assert len(elf) == len(patched) and all(i in cave or i in entries for i in changed)


def test_speaker_names_stay_on_screen():
    """A name starts at x 4 and has at most the whole first line."""
    assert max(english.width(name) for name in english.speakers().values()) <= 464


def test_mimicry_heading_fits():
    """Every monster's "name's Hands" and "/name" on the mimicry screen, narrowed as the token stub does it."""
    rows = english.read_rows()
    names = {row["en"]: english.fitted(row["en"], row) for key, row in rows.items() if key.startswith("r017")}
    part = max(english.width(rows[f"m036_{n:03d}"]["en"]) for n in range(94, 98))
    assert rows["e0E57D8"]["en"] == "'s" and names
    for plain, name in names.items():  # `name` as stored: some are in narrow letters already
        assert re.fullmatch(r"[ -~]+", plain)
        assert english.width(strtokens.joined(name + strtokens.OWNER)) + part <= 174, name
        assert english.width(strtokens.joined("／" + name)) <= 160, name
    assert strtokens.joined("Grassbug" + strtokens.OWNER) == "Grassbug's "
    assert strtokens.joined("Pinky") == "Pinky"


def entry(key):
    return batches.index()[key]


@pytest.mark.parametrize("key,en,problem", [
    ("s004_04604", "%C001☆ You can now use the Pout \"Hey, stand still!\"", None),
    ("s004_04604", "☆ You can now use the Pout \"Hey, stand still!\"", "control codes differ"),
    ("s003_07228", "[Elise] Hm? What is it, Mister?", None),
    ("s003_07228", "Hm? What is it?", "control codes differ"),
    ("s003_07228", "[Elise] Hm？", "unencodable"),
    ("s003_07228", "[Elise] 100% sure", "bare %"),
])
def test_check(key, en, problem):
    found = batches.problems(entry(key), en, batches.glossary())
    assert (not found) if problem is None else any(problem in p for p in found), found


def test_terms_match_the_longest_name():
    terms = batches.glossary()
    row = {"id": "x", "jp": "ネコマタ退治", "raw": "ネコマタ退治", "box": "x", "en": ""}
    assert batches_terms(row, "Forked Cat Hunt", terms) == []
    assert batches_terms(row, "Forked Cat", terms) == ["glossary: ネコマタ退治 -> Forked Cat Hunt"]


def batches_terms(row, en, terms):
    before, batches.width_problems = batches.width_problems, lambda *a: []
    try:
        return batches.problems(row, en, terms)
    finally:
        batches.width_problems = before
