"""Disassemble work/EBOOT.ELF (analysis). `python tools/dis.py 8814e00 [count]`; `--table VA N` dumps words."""
import pathlib
import struct
import sys

import capstone

ELF = (pathlib.Path(__file__).resolve().parent.parent / "work/EBOOT.ELF").read_bytes()
BASE = 0x8804000 - 0x54


def off(va):
    return va - BASE


def word(va):
    return struct.unpack_from("<I", ELF, off(va))[0]


def disasm(va, n):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    for i in range(n):
        a = va + i * 4
        raw = ELF[off(a):off(a) + 4]
        ins = next(md.disasm(raw, a), None)
        yield a, f"{ins.mnemonic} {ins.op_str}" if ins else f".word 0x{word(a):08x}"


def main():
    if sys.argv[1] == "--table":
        va, n = int(sys.argv[2], 16), int(sys.argv[3])
        for i in range(n):
            print(f"{i:x}: {word(va + i * 4):08x}")
        return
    va = int(sys.argv[1], 16)
    for a, s in disasm(va, int(sys.argv[2]) if len(sys.argv) > 2 else 40):
        print(f"{a:08x}  {s}")


if __name__ == "__main__":
    main()
