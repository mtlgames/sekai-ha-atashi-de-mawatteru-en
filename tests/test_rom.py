"""The dump is the supported one, and its ISO tree reads. Skipped in a clone without the ROM."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import check_rom
import iso9660

needs_rom = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


@needs_rom
def test_dump_hash():
    check_rom.check()


@needs_rom
def test_iso_listing():
    with open(build.ROM, "rb") as f:
        paths = {p for p, *_ in iso9660.listing(f)}
    assert "/PSP_GAME/SYSDIR/EBOOT.BIN" in paths
    assert "/PSP_GAME/USRDIR/SCR/ALL_CMP_RLS.BIN.GZ" in paths
