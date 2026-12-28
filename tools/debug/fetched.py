"""Which message slots (banks 36-45) does the EBOOT's code fetch? A line-by-line reading of the disassembly.

    python -X utf8 tools/debug/fetched.py [BANK]      (needs work/eboot.asm)

Follows, inside each function, the registers that hold a bank's pointer table: loaded from 0x724(..) + 4 * bank, kept
in a stack slot, copied, or read back from a struct field that some function stored it in. Then lists the constant
slots loaded from it. "computed" marks a bank that is also read with an index worked out at run time, with the
addresses: those slots have to be read by hand. It proves nothing about a bank it calls computed.
"""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
LINE = re.compile(r"([0-9a-f]{8})  (\S+) ?(.*)")
MEM = re.compile(r"(-?(?:0x)?[0-9a-f]*)\((\$\w+)\)")
BANKS = range(36, 46)


def functions():
    """Instruction lists, split after each `jr $ra` and its delay slot."""
    block, stop = [], 0
    for text in (ROOT / "work/eboot.asm").read_text(encoding="utf-8", errors="replace").splitlines():
        found = LINE.match(text)
        if not found:
            continue
        address, op, rest = found.groups()
        block.append((address, op, [a.strip() for a in rest.split(",")]))
        if stop:
            yield block
            block, stop = [], 0
        elif op == "jr" and rest.strip() == "$ra":
            stop = 1


def offset(text):
    found = MEM.fullmatch(text)
    return (int(found[1] or "0", 0), found[2]) if found else (None, None)


def read(block, fields, used, computed):
    """Fills `used` {bank: {slot: address}}, `computed` {bank: [address]} and `fields` {struct offset: bank}."""
    holds = {}  # register or stack slot -> "table" | bank number
    for address, op, args in block:
        if op == "lw":
            at, base = offset(args[1])
            value = None
            if at == 0x724 and base != "$sp":
                value = "table"
            elif base == "$sp":
                value = holds.get(("sp", at))
            elif holds.get(base) == "table" and at is not None and at % 4 == 0 and at // 4 in BANKS:
                value = at // 4
            elif isinstance(holds.get(base), int):
                used[holds[base]].setdefault(at // 4, address)
            elif isinstance(holds.get(base), str) and holds[base].startswith("0x"):
                value = f"*{holds[base]}{at:+#x}"  # a global: a screen's struct
            elif isinstance(holds.get(base), str) and (holds[base], at) in fields:
                value = fields[holds[base], at]
            holds[args[0]] = value
        elif op == "lui":
            holds[args[0]] = args[1]
        elif op == "sw":
            at, base = offset(args[1])
            if base == "$sp":
                holds["sp", at] = holds.get(args[0])
            elif isinstance(holds.get(args[0]), int) and str(holds.get(base)).startswith("*"):
                fields[holds[base], at] = holds[args[0]]
        elif op == "move":
            holds[args[0]] = holds.get(args[1])
        elif op == "addu":
            bank = next((holds[a] for a in args[1:] if isinstance(holds.get(a), int)), None)
            if bank is not None:
                computed[bank].append(address)
            holds[args[0]] = None
        elif op[0] not in "bj" and op != "nop" and args and op[:2] not in ("sb", "sh"):
            holds[args[0]] = None


def scan():
    blocks, fields = list(functions()), {}
    for _ in range(3):  # a field may be stored later in the file than it is read
        used, computed = collections.defaultdict(dict), collections.defaultdict(list)
        for block in blocks:
            read(block, fields, used, computed)
    return used, computed, fields


def main():
    used, computed, fields = scan()
    print("struct fields that hold a bank:", {f"{s}[{at:#x}]": v for (s, at), v in fields.items()})
    for bank in [int(sys.argv[1])] if len(sys.argv) > 1 else BANKS:
        print(f"m{bank:03d}: {len(used[bank])} slots", " ".join(map(str, sorted(used[bank]))))
        if computed[bank]:
            print("      computed at", " ".join(computed[bank]))


if __name__ == "__main__":
    main()
