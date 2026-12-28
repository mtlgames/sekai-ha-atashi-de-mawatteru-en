"""Decrypt the disc's ~PSP EBOOT.BIN to work/EBOOT.ELF (analysis only; never shipped)."""
import pathlib

import pyeboot

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "work/iso/PSP_GAME/SYSDIR/EBOOT.BIN"
OUT = ROOT / "work/EBOOT.ELF"


def main():
    OUT.parent.mkdir(exist_ok=True)
    pyeboot.decrypt(str(SRC), str(OUT))
    elf = OUT.read_bytes()
    print(len(elf), elf[:4])


if __name__ == "__main__":
    main()
