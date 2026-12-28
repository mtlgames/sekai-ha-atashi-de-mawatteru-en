"""build.py: build/sekai-atashi_en.iso from the original dump plus every replaced file.

    python -X utf8 tools/build.py [--out build/other.iso]

Checks the dump against rom.sha1 first. Leaf paths match arc.py x, relative to USRDIR."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arc
import check_rom
import iso9660

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Sekai ha Atashi de Mawatteru.iso"
OUT = ROOT / "build" / "sekai-atashi_en.iso"


def replacements(edit):
    """Rebuild the same files arc.disc_leaves extracts, directly from the dump."""
    files = {}
    prefix = "/PSP_GAME/USRDIR/"
    with ROM.open("rb") as disc:
        for path, lba, size, _ in iso9660.listing(disc):
            if not path.startswith(prefix) or path.upper().endswith(arc.MEDIA_SUFFIXES):
                continue
            disc.seek(lba * 2048)
            files[path] = arc.repack(disc.read(size), path[len(prefix):], edit)
    return files


def build_image(out, edit, system=None):
    check_rom.check()
    if out.exists() and out.samefile(ROM):
        raise ValueError("output would overwrite the original dump")
    out.parent.mkdir(parents=True, exist_ok=True)
    files = replacements(edit)
    files.update(system or {})
    writes = []
    iso9660.patch(ROM, out, files, writes)
    log_writes(ROM, out.with_suffix(".writes"), writes)
    print(f"{out}: {len(files)} files rebuilt, {len(writes)} writes logged")


def log_writes(original, path, writes):
    """romdiff.py --writes format, against the clean dump (bytes past its end count as FF)."""
    with original.open("rb") as disc, path.open("w", encoding="ascii", newline="\n") as log:
        for at, data, name in writes:
            disc.seek(at)
            old = disc.read(len(data)).ljust(len(data), b"\xff")
            if data:
                log.write(f"{at:X} {old.hex()} {data.hex()} {name}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--marker", action="store_true", help="diagnostic IDs in every text slot")
    args = ap.parse_args()
    if args.marker:
        import marker
        marker.build_markers(args.out)
    else:
        import english
        english.build_english(args.out)


if __name__ == "__main__":
    main()
