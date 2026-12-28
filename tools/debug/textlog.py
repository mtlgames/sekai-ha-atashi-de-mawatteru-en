"""textlog.py: which strings the game draws, and where. PPSSPP has no Lua, so the hook is game code.

Every string of a menu, message or battle goes through the blit function 0x08896C58 (text object, string). In the
emulator's RAM its first instruction is sent to a stub that appends (x, y, alignment, string) to a buffer in the
unused rest of the code cave, then goes on as before. Nothing is written to the disc image.

    log = TextLog(game)        # once the EBOOT is loaded, before the first text (100 frames in)
    ...                        # game.step() now empties the buffer as it goes
    log.take()                 # [Drawn(x, y, align, text)] drawn since the last take

The game draws a string when it changes, not every frame: a screen's texts are those since it was opened.
Works on the original (no hook at the entry) and on the English build (the entry already jumps to the token stub; a
logged string then still holds its tokens: Names.expand resolves them)."""
import re
import struct
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.append(str(Path(__file__).resolve().parents[1]))
import strtokens  # noqa: E402

ENTRY = 0x08896C58
STUB = 0x088C0400
POINTER = 0x088C05F0  # where the next record goes; 0 = off
BUFFER, END = 0x088C0600, 0x088C4C00
CHUNK = 20  # frames between two looks at the buffer
# Where text may be drawn from ($sp). user_main has 256 KB at the top of RAM. A menu's loader thread has 4 KB at
# 0x09F9C400; the token stub (0x420 bytes) and the drawing under it were seen to write 0x700 of them (write
# breakpoints), so at least half must be free on entry.
STACKS = ((0x09FC0000, 0x0A000000), (0x09F9CC00, 0x09F9D400))

# Free here: $v0, $v1, $t4-$t9. $a0-$a3 are the arguments. Record: x, y, flags, $sp (u32 each), UTF-16, zero, padding.
SOURCE = """
    lui $t4, 0x88c
    lw $t5, 0x5f0($t4)
    beqz $t5, out
    nop
    beqz $a1, out
    lui $t6, 0x88c
    ori $t6, $t6, 0x4800
    sltu $t6, $t5, $t6
    beqz $t6, out
    lw $t6, 0x44($a0)
    lw $t7, 0x3c($a0)
    addu $t6, $t6, $t7
    sw $t6, 0($t5)
    lw $t6, 0x48($a0)
    lw $t7, 0x40($a0)
    addu $t6, $t6, $t7
    sw $t6, 4($t5)
    lw $t6, 0x38($a0)
    sw $t6, 8($t5)
    sw $sp, 12($t5)
    addiu $t5, $t5, 16
    move $t7, $a1
    addiu $t8, $zero, 500
copy:
    lhu $t6, 0($t7)
    sh $t6, 0($t5)
    addiu $t7, $t7, 2
    addiu $t5, $t5, 2
    beqz $t6, done
    addiu $t8, $t8, -1
    bnez $t8, copy
    nop
    sh $zero, 0($t5)
    addiu $t5, $t5, 2
done:
    addiu $t5, $t5, 3
    srl $t5, $t5, 2
    sll $t5, $t5, 2
    sw $t5, 0x5f0($t4)
out:
"""


class Drawn(NamedTuple):
    x: float
    y: float
    align: int  # 1 centre, 2 right, 4 middle, 8 bottom
    text: str


class TextLog:
    def __init__(self, game):
        self.game, self.rows = game, []
        self.looks = []  # the rows of each look at the buffer: a screen is drawn within one
        first, second = struct.unpack("<II", game.mem(ENTRY, 8))
        if (first, second) == strtokens.DISPLACED[ENTRY]:
            onward = "addiu $sp, $sp, -0x50\nsw $ra, 0x2c($sp)\nj 0x08896C60\nnop"
        elif first >> 26 == 2 and second == 0:
            onward = f"j {strtokens.jump_target(first, ENTRY):#x}\nnop"
        else:
            raise ValueError(f"unexpected code at {ENTRY:#x}: {first:08X} {second:08X}")
        if any(game.mem(STUB, END - STUB)):
            raise ValueError("the log's memory is in use")
        code = strtokens.assemble(SOURCE + onward, STUB)
        if STUB + len(code) > POINTER:
            raise ValueError("stub too long")
        game.write(STUB, code)
        game.write(POINTER, struct.pack("<I", BUFFER))
        game.write(ENTRY, struct.pack("<II", 0x08000000 | STUB >> 2 & 0x3FFFFFF, 0))
        self.step, game.step = game.step, self.logged_step

    def logged_step(self, frames, keys=()):
        while frames > 0:
            self.step(min(frames, CHUNK), keys)
            frames -= CHUNK
            self.drain()

    def drain(self):
        end = self.game.u32(POINTER)
        if end == BUFFER:
            return
        before = len(self.rows)
        data = self.game.mem(BUFFER, end - BUFFER)
        self.game.write(POINTER, struct.pack("<I", BUFFER))
        if end >= 0x088C4800:
            raise ValueError("text log full: look at it more often")
        at = 0
        while at < len(data):
            x, y, align, stack = struct.unpack_from("<iiII", data, at)
            at += 16
            stop = at
            while data[stop:stop + 2] != b"\0\0":
                stop += 2
            text = data[at:stop].decode("utf-16-le", "replace")
            if not any(low <= stack < high for low, high in STACKS) and any("\ue000" <= c <= "\uf8ff" for c in text):
                raise ValueError(f"tokens drawn on a small stack: sp {stack:08X}, {text!r}")
            self.rows.append(Drawn(x / 64, y / 64, align & 15, text))
            at = (stop + 2 + 3) & ~3
        self.looks.append(self.joined(self.rows[before:]))

    def take(self):
        """The strings drawn since the last call, each string and place once. Characters drawn one by one next to
        each other (the typewriter) are joined into lines."""
        rows, self.rows = self.rows, []
        return self.joined(rows)

    @staticmethod
    def joined(rows):
        out, last = [], None
        for row in rows:
            if len(row.text) == 1 and last and last[-1].y == row.y and 0 <= row.x - last[-1].x <= 40:
                last.append(row)
            else:
                last = [row]
                out.append(last)
        return list(dict.fromkeys(part[0]._replace(text="".join(r.text for r in part)) for part in out))


class Names:
    """From a drawn string to the script rows that hold it, on the English build."""

    def __init__(self, iso):
        import english
        import extract
        import verify_build
        font = dict(extract.leaves(Path(iso)))[english.FONT_PATHS[0]]
        self.pool = verify_build.pool_strings(font, [], "font")
        self.rows = english.read_rows()
        self.whole, self.parts = {}, []
        for paths, data, slots in extract.sources():
            for slot in slots:
                row = self.rows.get(slot.key)
                if not row or not row["en"] or row["box"] == "dialogue":
                    continue
                text = english.encode(slot, row, verify_build.Plain()).decode(slot.encoding)
                if re.search(r"%[0-9]*[sd]", text):
                    pattern = "".join(p if p == ".*" else re.escape(p) for p in
                                      re.split(r"(\.\*)", re.sub(r"%[0-9]*[sd]", ".*", self.plain(text))))
                    self.parts.append((re.compile(pattern, re.S), slot.key))
                self.whole.setdefault(self.plain(text), []).append(slot.key)

    @staticmethod
    def plain(text):
        """Condensed letters back to ASCII, without control codes, line breaks as spaces."""
        text = "".join(chr((ord(c) - 0xA000) % 0x60 + 0x20) if 0xA000 <= ord(c) < 0xA0C0 else c for c in text)
        text = re.sub(r"%[A-Za-z][0-9]+", "", text)
        return re.sub(r"[\\\n\r ]+", " ", text).strip()

    def expand(self, text):
        return strtokens.joined("".join(self.pool.get(c, c) for c in text))

    def spans(self, rows, most=40):
        """The script rows held by each drawn row. The game draws a wrapped description word by word, so runs of
        drawn rows are also tried as one text."""
        if not hasattr(self, "tight"):
            self.tight = {}
            for text, keys in self.whole.items():
                self.tight.setdefault(text.replace(" ", ""), []).extend(keys)
            self.starts = {text[:4] for text in self.tight}
        texts = [self.plain(self.expand(row.text)).replace(" ", "") for row in rows]
        out = [self.ids(row.text) for row in rows]
        for first in range(len(rows)):
            joined = ""
            for last in range(first, min(first + most, len(rows))):
                joined += texts[last]
                if len(joined) >= 4 and joined[:4] not in self.starts:
                    break
                if last > first and (keys := self.tight.get(joined)):
                    for n in range(first, last + 1):
                        out[n] = list(dict.fromkeys([*out[n], *keys]))
        return out

    def width(self, text):
        """Pixels of the widest line as drawn, condensed letters included."""
        import english
        lines = re.split(r"[\\\n]", self.expand(text))
        return max(english.width(line.rstrip(" \u3000")) for line in lines)

    def ids(self, text):
        """The rows whose English is this drawn text (a text shared by several rows returns them all)."""
        if strtokens.OWNER in text:
            return ["e0E57D8", *self.ids(text.partition(strtokens.OWNER)[0])]
        text = self.plain(self.expand(text))
        found = list(self.whole.get(text, ()))
        return found or [key for pattern, key in self.parts if pattern.fullmatch(text)]
