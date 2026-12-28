"""Places in the code that draw text and that no tour scene has reached: a screen can be missing from the tour although
each of its strings was seen elsewhere (the found-item screen was).

    python -X utf8 tools/debug/unseen_calls.py [--root work/qa/tour]

A text call is a jal to one of DRAW with constant x ($a2) and y ($a3) set shortly before it. Its position is looked up
in every scene's text.tsv. A position used by two screens counts as seen for both; a computed position is not checked,
only counted. Prints the unseen calls, grouped by function. Analysis only: exit 0 always.
"""
import argparse
import collections
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import mipsdis  # noqa: E402

DRAW = {0x0881CA1C: "text", 0x0881CB2C: "centred", 0x0881CD4C: "number"}
START, END = 0x08804000, 0x0889F000
JR_RA = 0x03E00008


def calls():
    """(call address, function start, kind, x, y); x and y None when they are not constants."""
    function, regs = START, {}
    words = [mipsdis.word(va) for va in range(START, END, 4)]
    for n, word in enumerate(words):
        va = START + 4 * n
        if word == JR_RA and n + 2 < len(words):
            function, regs = va + 8, {}
        if word >> 26 == 9:  # addiu
            rs, rt, imm = word >> 21 & 31, word >> 16 & 31, struct.unpack("<h", struct.pack("<H", word & 0xFFFF))[0]
            regs[rt] = imm if rs == 0 else None
        elif word >> 26 == 0:
            rd = word >> 11 & 31
            regs[rd] = regs.get(word >> 21 & 31) if word & 0x7FF == 0x21 and not word >> 16 & 31 else None
        elif word >> 26 in (8, 10, 11, 12, 13, 14, 15, 32, 33, 34, 35, 36, 37):
            regs[word >> 16 & 31] = None
        if n and words[n - 1] >> 26 == 3:  # the delay slot has run: judge the call before it
            target = (words[n - 1] & 0x3FFFFFF) << 2
            if target in DRAW:
                yield va - 4, function, DRAW[target], regs.get(6), regs.get(7)
            regs = {r: v for r, v in regs.items() if 16 <= r <= 23}  # a call keeps only $s0-$s7


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT / "work/qa/tour")
    args = ap.parse_args()
    seen = set()
    for file in args.root.glob("*/text.tsv"):
        for line in file.read_text(encoding="utf-8").splitlines():
            _, x, y, *_ = line.split("\t")
            seen.add((round(float(x)), round(float(y))))
    found, total, computed = collections.defaultdict(list), 0, 0
    for va, function, kind, x, y in calls():
        total += 1
        if x is None or y is None:
            computed += 1
        elif (x, y) not in seen:
            found[function].append(f"{va:08X} {kind} x{x} y{y}")
    for function, rows in found.items():
        print(f"{function:08X}: " + "; ".join(rows))
    print(f"{total} calls, {computed} with a computed position, {sum(map(len, found.values()))} unseen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
