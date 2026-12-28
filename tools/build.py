"""build.py: build/sekai-atashi_en.iso from the original dump plus every replaced file.

    python -X utf8 tools/build.py [--out build/other.iso]

Checks the dump against rom.sha1 first. replacements() returns {path in the ISO: new bytes}."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom
import iso9660

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Sekai ha Atashi de Mawatteru.iso"
OUT = ROOT / "build" / "sekai-atashi_en.iso"


def replacements():
    return {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    check_rom.check()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    files = replacements()
    iso9660.patch(str(ROM), str(args.out), files)
    print(f"{args.out}: {len(files)} files replaced")


if __name__ == "__main__":
    main()
