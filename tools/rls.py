"""The event script bytecode (.rls members of SCR/ALL_CMP_RLS.BIN.GZ). Format: docs/re/script.md.

`python tools/rls.py` checks all five files (parse, identity rebuild); `--strings` dumps every string.
"""
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RLS_DIR = ROOT / "work/unpacked/SCR/ALL_CMP_RLS.BIN.GZ"

HEADER = 0x30          # eight entry words, the end word, three zero words; code follows
W = "w"                # plain value
T = "off"              # file offset (jump target, event script, variable)
S = "str"              # NUL-terminated Shift-JIS, then padding to 4 bytes

# Fixed layouts: opcode -> one letter per operand word (w value, o file offset).
_FIXED = {
    0x00: "", 0x01: "", 0x02: "w", 0x03: "", 0x04: "",
    **{op: "o" for op in (0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0D, 0x12, 0x40, 0x52)},
    0x13: "", 0x14: "", 0x15: "", 0x16: "", 0x17: "wo",
    0x1B: "ww", 0x1C: "ww", 0x1D: "ww", 0x1E: "ww", 0x1F: "ww", 0x20: "ww",
    0x21: "w", 0x22: "", 0x23: "w", 0x24: "",
    0x27: "wo", 0x28: "wo", 0x29: "w", 0x2A: "wo", 0x2B: "w", 0x2C: "ww",
    0x2D: "w", 0x2E: "w", 0x2F: "w", 0x30: "", 0x31: "w", 0x33: "ww", 0x34: "ww",
    # map object definitions: one word is the script the object runs
    0x35: "wo" + "w" * 29, 0x36: "wo" + "w" * 30, 0x37: "wo" + "w" * 28,
    0x38: "wwwo" + "w" * 30, 0x39: "wo" + "w" * 27,
    0x3A: "w", 0x3B: "w", 0x3C: "w", 0x3D: "w", 0x3E: "w", 0x3F: "www",
    0x41: "wo", 0x42: "", 0x43: "w", 0x44: "ww", 0x45: "w", 0x46: "", 0x47: "",
    0x48: "w", 0x49: "w", 0x4A: "ww", 0x4B: "wwo", 0x4C: "ww", 0x4D: "", 0x4E: "w",
    0x4F: "wpw", 0x50: "wwww", 0x51: "wo",
}
# 'p': a file offset where nonzero (0 = none). 'o': always a file offset.
MAP_OBJECT_OPS = (0x35, 0x36, 0x37, 0x38, 0x39)


def _indirect(op, words):
    """Operand kinds of the opcodes whose layout depends on an 'indirect' flag."""
    kinds = [W] * len(words)
    if op == 0x0C:                       # type, indirect, value
        flag, offs = 1, ()
    elif op == 0x0E:                     # type, ?, variable, factor
        flag, offs = None, (2,)
    elif op in (0x0F, 0x10, 0x11):       # type, indirect, variable, value
        flag, offs = 1, (2,)
    else:                                # 0x18-0x1A: flag index, indirect, value
        flag, offs = 1, ()
    for i in offs:
        kinds[i] = T
    if flag is not None and words[flag]:
        kinds[-1] = T
    return kinds


_VARIABLE = {0x0C: 3, 0x0E: 4, 0x0F: 4, 0x10: 4, 0x11: 4, 0x18: 3, 0x19: 3, 0x1A: 3}


class Instr:
    def __init__(self, off, op, args):
        self.off, self.op, self.args = off, op, args   # args: [kind, value]

    def size(self):
        return 4 + sum((len(v[0]) + len(v[1])) if k == S else 4 for k, v in self.args)

    def __repr__(self):
        return f"{self.off:05x} {self.op:02x} {self.args}"


class Script:
    def __init__(self, data):
        self.data = data
        self.header = list(struct.unpack_from("<12I", data))
        if self.header[8] != (len(data) + 15) // 16 * 16:
            raise ValueError("header word 8 is not the aligned file size")
        self.code = []
        a = HEADER
        while a < len(data):
            ins, a = self._read(a)
            self.code.append(ins)

    def _word(self, a):
        return struct.unpack_from("<I", self.data, a)[0]

    def _string(self, a):
        """[text bytes, NUL and padding] starting at a, and the next offset."""
        end = self.data.index(b"\0", a)
        nxt = (end + 4) & ~3
        return [self.data[a:end], self.data[end:nxt]], nxt

    def _read(self, start):
        op = self._word(start)
        a = start + 4
        args = []
        if op == 0x25:                              # voice/pose type, message
            args.append([W, self._word(a)])
            s, a = self._string(a + 4)
            args.append([S, s])
        elif op == 0x32:                            # message used in place
            s, a = self._string(a)
            args.append([S, s])
        elif op == 0x26:                            # three choices, each with a word
            for _ in range(3):
                s, a = self._string(a)
                args.append([S, s])
                value = self._word(a)          # where this choice jumps
                args.append([T if value else W, value])
                a += 4
        elif op in _VARIABLE:
            words = [self._word(a + 4 * i) for i in range(_VARIABLE[op])]
            args = [[k, v] for k, v in zip(_indirect(op, words), words)]
            a += 4 * len(words)
        elif op in _FIXED:
            for c in _FIXED[op]:
                value = self._word(a)
                args.append([T if c == "o" or (c == "p" and value) else W, value])
                a += 4
        else:
            raise ValueError(f"unknown opcode {op:#x} at {start:#x}")
        return Instr(start, op, args), a

    def strings(self):
        """(instruction, argument index, file offset of the text, bytes) for every string operand."""
        for ins in self.code:
            a = ins.off + 4
            for i, (kind, val) in enumerate(ins.args):
                if kind == S:
                    yield ins, i, a, val[0]
                    a += len(val[0]) + len(val[1])
                else:
                    a += 4

    def build(self, replace=None):
        """Bytes of the file, with `replace` = {string file offset: new bytes} and every offset moved."""
        replace = dict(replace or {})
        texts, starts, new = {}, [], HEADER
        for ins, i, off, old in self.strings():
            if off in replace:
                text = replace.pop(off)
                if b"\0" in text:
                    raise ValueError(f"NUL in string at {off:#x}")
                pad = 4 - len(text) % 4
                texts[ins.off, i] = [text, b"\0" * pad]
        if replace:
            raise KeyError(f"no string at {[hex(o) for o in replace]}")
        rebuilt = []
        for ins in self.code:
            args = [[k, texts.get((ins.off, i), v)] for i, (k, v) in enumerate(ins.args)]
            out = Instr(new, ins.op, args)
            starts.append((ins.off, out.off, ins.size(), out.size()))
            rebuilt.append(out)
            new += out.size()
        moved = {}
        for old, at, old_size, new_size in starts:
            for d in range(0, old_size, 4):
                if d == 0 or old_size == new_size:
                    moved[old + d] = at + d
        head = list(self.header)
        if new != len(self.data):
            head[8] = (new + 15) // 16 * 16
        parts = [struct.pack("<12I", *head)]
        for ins in rebuilt:
            parts.append(struct.pack("<I", ins.op))
            for kind, val in ins.args:
                if kind == S:
                    parts.append(val[0] + val[1])
                elif kind == T:
                    parts.append(struct.pack("<I", moved[val]))
                else:
                    parts.append(struct.pack("<I", val))
        return b"".join(parts)


def load_all():
    return {p.name: Script(p.read_bytes()) for p in sorted(RLS_DIR.glob("*.rls"))}


def main():
    total = 0
    for name, script in load_all().items():
        if script.build() != script.data:
            raise SystemExit(f"{name}: identity rebuild differs")
        found = list(script.strings())
        total += len(found)
        if "--strings" in sys.argv:
            for ins, i, off, text in found:
                print(f"{name}\t{off:05x}\t{ins.op:02x}.{i}\t{text.decode('cp932')}")
        else:
            targets = sum(1 for c in script.code for k, _ in c.args if k == T)
            print(f"{name}: {len(script.code)} instructions, {targets} offsets, {len(found)} strings, identity ok")
    print(total, "strings", file=sys.stderr)


if __name__ == "__main__":
    main()
