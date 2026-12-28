"""The marker inserter should also be usable for ordinary translations."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import arc
import build
import extract
import fontbin
import insert
import iso9660
import layout
import marker


def test_message_growth_preserves_holes():
    # Three messages, including the engine's four-byte empty entry.
    data = (struct.pack("<4I4sII", 28, 32, 36, 0, b"DTBL", 24, 3) +
            "A\0\0\0B\0".encode("utf-16le"))
    slots = list(extract.messages(36, data))
    edited = insert.messages(data, slots, {"m036_000": "Long".encode("utf-16le")})
    rebuilt = list(extract.messages(36, edited))
    assert [s.raw(edited).decode("utf-16le") for s in rebuilt] == ["Long", "", "B"]
    assert rebuilt[1].size == 4


def test_fixed_slot_must_terminate():
    slot = extract.Slot("test", 1, 4, extract.WIDE, "test")
    assert insert.fixed(b"0ABCD1", [slot], {"test": b"a\0"}) == b"0a" + bytes(3) + b"1"
    for bad in (b"a", b"a\0b\0"):
        with pytest.raises(ValueError):
            insert.fixed(b"0ABCD1", [slot], {"test": bad})


def test_font_pairs_fit_and_leave_original_alone():
    with build.ROM.open("rb") as iso:
        path, lba, size, _ = next(row for row in iso9660.listing(iso) if row[0].endswith("/FONT/FONT.BIN.GZ"))
        iso.seek(lba * 2048)
        _, raw = next(arc.walk(iso.read(size), path))
    old = fontbin.Font(raw)
    new = fontbin.Font(old.pairs(marker.PAIRS))
    assert new.width("Potion") == old.width("Potion")
    assert len("(0X1) " + "".join(marker.PAIRS.values())) == 9
    for ch in marker.PAIRS.values():
        w, h, x, y, advance, pixels = new.glyph(ch)
        assert 0 < w + x <= advance <= 16 and h + y <= 20
        assert max(map(max, pixels)) > 10
        assert old.glyph(ch) is None
    with pytest.raises(ValueError):
        old.pairs({"ab": "x"})


def test_marker_groups_and_controls():
    tags = marker.ids(marker.rows())
    assert len(tags) == len(set(tags.values())) == 6979
    assert tags["r006_000_000"] == "0X1"
    assert layout.groups("r005_000_004", "r005_name", "") == ("inventory", "catalog_item", "equipment")
    line = "%X0004%n%s000%X0108%T006body\\%w005end"
    assert layout.visible(line, "speaker") == "Ｗ" * 5
    assert layout.visible(line, "dialogue") == "body\nend"
