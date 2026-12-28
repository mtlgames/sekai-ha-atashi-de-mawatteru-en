"""String tokens: one private-use character draws a whole string, so fixed-width record fields hold full English.

A 9-character item field stores U+E000+n. The three text entry points of the EBOOT (blit and two measuring
functions) are hooked: a string holding a token is expanded into a stack buffer first. Nothing else changes.

The strings live in FONT.BIN's own glyph table (65536 u32 offsets), in the entries of code points the game never
draws, so the font keeps its size. The loader (0x08896680) adds the font address to every nonzero entry, pool words
included; the stub subtracts it again. See docs/re/tokens.md.
"""
import struct
from pathlib import Path

import capstone
import keystone

REVIEWED = Path(__file__).resolve().with_name("hook_code.tsv")
BASE = 0x08804000 - 0x54  # VA - file offset in the ELF
CAVE = 0x088C0000  # JIS -> UTF-16 table (0x088A4E0C), indexes past 0x7426: no JIS X 0208 code reaches them
CAVE_END = 0x088C4E00
FIRST, LAST = 0xE000, 0xF8FF
POOL = ((0xA0C0, 0xDFFF), (0x3400, 0x4DFF))  # vacant table entries that hold the strings (A000-A0BF: condensed letters)
LIMIT = 500  # UTF-16 units in the expansion buffer
FONT = 0x68  # text object -> font data

# entry point: (displaced words, continuation after them). In both measuring functions the displaced pair is a
# branch-likely on a null string, replayed by hand.
HOOKS = {
    "blit": (0x08896C58, "addiu $sp, $sp, -0x50; sw $ra, 0x2c($sp); j 0x08896C60; nop"),
    "line": (0x0889723C, "beqz $a1, null; nop; lw $t3, 0x68($a0); j 0x08897268; nop; null: j 0x08897244; nop"),
    "text": (0x0889732C, "beqz $a1, null; nop; lw $v0, 0x68($a0); j 0x08897358; nop; null: j 0x08897334; nop"),
}

# a0 = text object, a1 = string. t9 is only a scratch register here: the game is linked without PIC.
# The calls take numbers, never labels: keystone sometimes turns `jal label` into a load from $gp and `jalr $t9`.
ENTRY = """
    beqz $a1, orig
    move $t0, $a1
scan:
    lhu $t1, 0($t0)
    beqz $t1, orig
    addiu $t0, $t0, 2
    srl $t1, $t1, 8
    addiu $t1, $t1, -0xe0
    sltiu $t1, $t1, 0x19
    beqz $t1, scan
    nop
    addiu $sp, $sp, -0x420
    sw $ra, 0x41c($sp)
    jal EXPAND
    addiu $t0, $sp, 0x10
    jal ORIG
    addiu $a1, $sp, 0x10
    lw $ra, 0x41c($sp)
    jr $ra
    addiu $sp, $sp, 0x420
orig:
"""
ORIG = 4 * 19  # from the start of ENTRY to `orig`

# a0 text object, a1 source, t0 destination; keeps a0, a2, a3. t9 counts the units left.
# A token before a full-width question mark gives only its first letter: the bestiary and the item book show an
# undiscovered entry as the first character of its name and three question marks.
EXPAND = """
expand:
    lw $t7, 0x68($a0)
    addiu $t9, $zero, {limit}
next:
    lhu $t1, 0($a1)
    beqz $t1, done
    addiu $a1, $a1, 2
    srl $t2, $t1, 8
    addiu $t2, $t2, -0xe0
    sltiu $t2, $t2, 0x19
    beqz $t2, put
    sll $t2, $t1, 2
    addu $t2, $t7, $t2
    lw $t2, 0x44($t2)
    beqz $t2, owner
    addiu $t2, $t2, 4
word:
    lw $t3, 0($t2)
    beqz $t3, next
    addiu $t2, $t2, 4
    subu $t3, $t3, $t7
    addiu $t4, $zero, 2
half:
    andi $t5, $t3, 0xffff
    beqz $t5, next
    srl $t3, $t3, 16
    beqz $t9, done
    addiu $t9, $t9, -1
    sh $t5, 0($t0)
    lhu $t6, 0($a1)
    ori $t8, $zero, 0xff1f
    beq $t6, $t8, next
    addiu $t0, $t0, 2
    addiu $t4, $t4, -1
    bnez $t4, half
    nop
    b word
    nop
put:
    beqz $t9, done
    addiu $t9, $t9, -1
    sh $t1, 0($t0)
    b next
    addiu $t0, $t0, 2
owner:
    addiu $t3, $sp, 0x10
    subu $t4, $t0, $t3
    addiu $t6, $zero, 0x27
    sh $t6, 0($t0)
    addiu $t6, $zero, 0x73
    sh $t6, 2($t0)
    addiu $t0, $t0, 4
    addiu $t9, $t9, -3
    sltiu $t6, $t4, 17
    bnez $t6, gap
    ori $t5, $zero, 0x9fe0
    sltiu $t6, $t4, 27
    bnez $t6, narrow
    nop
    ori $t5, $zero, 0xa040
narrow:
    lhu $t6, 0($t3)
    addiu $t8, $t6, -0x21
    sltiu $t8, $t8, 0x5e
    beqz $t8, wide
    addiu $t3, $t3, 2
    addu $t6, $t6, $t5
    sh $t6, -2($t3)
wide:
    bne $t3, $t0, narrow
    nop
    lhu $t6, 0x10($sp)
    ori $t8, $zero, 0xff0f
    beq $t6, $t8, end
    nop
gap:
    addiu $t6, $zero, 0x20
    sh $t6, 0($t0)
    b next
    addiu $t0, $t0, 2
done:
    lhu $t6, 0x10($sp)
    ori $t8, $zero, 0xff0f
    bne $t6, $t8, end
    addiu $t3, $sp, 0x10
    subu $t4, $t0, $t3
    sltiu $t6, $t4, 30
    beqz $t6, narrow
    ori $t5, $zero, 0x9fe0
end:
    jr $ra
    sh $zero, 0($t0)
"""

# The mimicry screen (0x08875B08, 0x088871D4, 0x088886A0) writes monster name + fragment 0E57D8 ("no") and, 57 px at
# most, a body part behind it, in 174 px. That fragment is now byte A0: its empty cell in the conversion table gives
# OWNER, a token without an entry, and the stub (`owner`) writes "'s ", in narrower letters throughout for a long name.
# A "/name" line of that screen with 14 letters or more is narrowed too (`done`). Letters that are narrow already (a name
# stored so) stay as they are. `owner` does not look at t9: these lines have about 30 of the buffer's 500 units.
OWNER = "\uf8fe"
CELL = 0x088A4F4C  # conversion table, codes A0 and A1
# single words: {address: (original, new)}. The item catalog writes an element's two-digit value 16 px behind its name
# (x 0x120, 0x158, 0x190, for gear without and with an attack value): each name moves left to the middle of its gap.
# The slime's mimicry page writes the monster at x 0x38, over the end of "Hands": now 0x42 (its ability line stays).
SINGLE = {CELL: (0xFF610000, 0xFF61F8FE), 0x08857A10: (0x24060038, 0x24060042),
          **{at + step: (0x24060000 | old, 0x24060000 | new) for at in (0x0889FF84, 0x088A00E0)
             for step, old, new in ((0, 0x120, 0x114), (0x1C, 0x158, 0x154), (0x38, 0x190, 0x188))}}  # addiu $a2, $zero, x


def joined(text):
    """What the stub makes of an expanded string: the same rules as `owner` and `done`."""
    def letters(part, base):
        return "".join(chr(base + ord(c) - 0x20) if "!" <= c <= "~" else c for c in part)
    if OWNER in text:
        name, _, rest = text.partition(OWNER)
        base = 0 if len(name) <= 8 else 0xA000 if len(name) <= 13 else 0xA060
        return (letters(name + "'s", base) if base else name + "'s") + " " + rest
    return letters(text, 0xA000) if text[:1] == "\uff0f" and len(text) >= 15 else text


# The typewriter breaks a line when the pen (state+8) has reached the limit (state+0x38, 16 px short of the pane), before
# it draws the next glyph: safe for glyphs up to 16 px. For a token, compare the pen after the word instead (its
# width is the pool entry's first word; the trailing space may hang over the edge).
WRAP = (0x0881B0CC, """
    lui $t0, 0x892
    lw $t1, 0x5218($t0)
    lhu $t1, -2($t1)
    lh $v0, 8($a1)
    srl $t2, $t1, 8
    addiu $t2, $t2, -0xe0
    sltiu $t2, $t2, 0x19
    beqz $t2, compare
    nop
    lw $t0, 0x5a84($t0)
    lw $t0, 0x68($t0)
    sll $t1, $t1, 2
    addu $t1, $t0, $t1
    lw $t1, 0x44($t1)
    beqz $t1, compare
    nop
    lw $t1, 0($t1)
    subu $t1, $t1, $t0
    addiu $t1, $t1, -SLACK
    blez $t1, compare
    nop
    addu $v0, $v0, $t1
compare:
    j 0x0881B0D4
    slt $at, $v0, $v1
""")
# A line's ink ends at most 159 px into a pane of 10 cells: the game clears no more than that. With 9 the outline of a
# letter in the 160th column stayed on the pane for every item opened after it.
SLACK = 8


# the two words each hook overwrites, in the dump
DISPLACED = {0x08896C58: (0x27BDFFB0, 0xAFBF002C), 0x0889723C: (0x54A0000A, 0x8C8B0068),
             0x0889732C: (0x54A0000A, 0x8C820068), WRAP[0]: (0x84A20008, 0x0043082A)}
CODE = (0x54, 0x9C8AC)  # file offsets of the code


def jump_target(word, at):
    """Where the jump or branch `word` at address `at` goes, or None for any other instruction."""
    op, rs, rt = word >> 26, word >> 21 & 31, word >> 16 & 31
    if op in (2, 3):
        return (at + 4 & 0xF0000000) | (word & 0x3FFFFFF) << 2
    if op in (4, 5, 6, 7, 20, 21, 22, 23) or op == 1 and rt in (0, 1, 2, 3, 16, 17, 18, 19) \
            or op in (17, 18) and rs == 8:
        return at + 4 + (((word & 0xFFFF) ^ 0x8000) - 0x8000 << 2)
    return None


def check_hook_sites(elf):
    """Each hook overwrites the two expected instructions, and nothing jumps to the second one."""
    for entry, words in DISPLACED.items():
        if struct.unpack_from("<II", elf, entry - BASE) != words:
            raise ValueError(f"hook {entry:08X}: not the expected instructions")
    for address, (old, _) in SINGLE.items():
        if struct.unpack_from("<I", elf, address - BASE) != (old,):
            raise ValueError(f"{address:08X}: not the expected word")
    inside = {entry + 4 for entry in DISPLACED}
    for off in range(*CODE, 4):
        word, = struct.unpack_from("<I", elf, off)
        if jump_target(word, off + BASE) in inside:
            raise ValueError(f"{off + BASE:08X} jumps into the middle of a hook")
    for (word,) in struct.iter_unpack("<I", elf[CODE[1]:len(elf) & ~3]):  # pointer and jump tables
        if word in inside:
            raise ValueError(f"a data word points into the middle of a hook: {word:08X}")


def assemble(source, address):
    ks = keystone.Ks(keystone.KS_ARCH_MIPS, keystone.KS_MODE_MIPS32 | keystone.KS_MODE_LITTLE_ENDIAN)
    code, _ = ks.asm(".set noreorder\n.set noat\n" + source, address)
    return bytes(code)


def assemble_hooks():
    """{address: word} of the hooks and their code cave, from the sources above."""
    code = assemble(EXPAND.format(limit=LIMIT), CAVE)
    out = {}
    hooks = [(entry, ENTRY + original.replace(";", "\n")) for entry, original in HOOKS.values()]
    hooks.append((WRAP[0], WRAP[1].replace("SLACK", str(SLACK))))
    for entry, source in hooks:
        start = CAVE + len(code)
        code += assemble(source.replace("EXPAND", hex(CAVE)).replace("ORIG", hex(start + ORIG)), start)
        out[entry], out[entry + 4] = 0x08000000 | start >> 2 & 0x3FFFFFF, 0
    out.update((CAVE + 4 * i, word) for i, (word,) in enumerate(struct.iter_unpack("<I", code)))
    out.update((address, new) for address, (_, new) in SINGLE.items())
    return out


def reviewed_hooks():
    """{address: word} of hook_code.tsv: the reviewed machine code, which doesn't depend on the assembler."""
    rows = [line.split("\t") for line in REVIEWED.read_text(encoding="utf-8").splitlines() if line[:1] != "#"]
    return {int(address, 16): int(word, 16) for address, word, _ in rows}


def put_words(elf, words):
    """The original EBOOT with `words` written: over the displaced instructions, or into the empty cave."""
    check_hook_sites(elf)
    sites = {*SINGLE, *(entry + n for entry in DISPLACED for n in (0, 4))}
    out = bytearray(elf)
    for address, word in words.items():
        at = address - BASE
        if address not in sites and (not CAVE <= address < CAVE_END or any(elf[at:at + 4])):
            raise ValueError(f"{address:08X} is neither a hook nor free cave space")
        out[at:at + 4] = struct.pack("<I", word)
    return bytes(out)


def patch_elf(elf):
    """The decrypted EBOOT with the hooks and their code cave."""
    words = assemble_hooks()
    if words != reviewed_hooks():
        raise ValueError(f"the assembled hooks are not the code in {REVIEWED.name}: review the change, then rewrite it "
                         "(python tools/strtokens.py)")
    return put_words(elf, words)


def listing():
    """hook_code.tsv for the current sources."""
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    lines = ["# The EBOOT hooks, word by word: address, word, disassembly. verify_build.py compares the build with it."]
    for address, word in sorted(assemble_hooks().items()):
        if address == CELL:
            lines.append(f"{address:08X}\t{word:08X}\t.word (conversion table, codes A0 and A1)")
            continue
        ins = next(md.disasm(struct.pack("<I", word), address))
        lines.append(f"{address:08X}\t{word:08X}\t{ins.mnemonic} {ins.op_str}".rstrip())
    return "\n".join(lines) + "\n"


class Pool:
    """Distinct strings, each one token. A pool entry is its width in pixels (u32), then UTF-16 and a terminator."""

    def __init__(self, width):
        self.strings, self.width = {}, width

    def token(self, text):
        if not text or any(not 0x0A <= ord(c) < 0xE000 for c in text) or len(text) > LIMIT:
            raise ValueError(f"cannot pool {text!r}")
        n = self.strings.setdefault(text, len(self.strings))
        if FIRST + n >= ord(OWNER):
            raise ValueError("out of tokens")
        return chr(FIRST + n)

    def write(self, font):
        """FONT.BIN with the pool and token entries in its glyph table."""
        out = bytearray(font)
        table = struct.unpack_from("<65536I", font, 0x44)
        spans = [[0x44 + 4 * a, 0x44 + 4 * (b + 1)] for a, b in POOL]
        for a, b in (*POOL, (FIRST, LAST)):
            if any(table[a:b + 1]):
                raise ValueError(f"glyphs in the pool range {a:04X}-{b:04X}")
        for text, n in self.strings.items():
            raw = struct.pack("<I", self.width(text)) + text.encode("utf-16le") + b"\0\0"
            raw += bytes(-len(raw) % 4)
            span = next((s for s in spans if s[0] + len(raw) <= s[1]), None)
            if span is None:
                raise ValueError("string pool is full")
            out[span[0]:span[0] + len(raw)] = raw
            struct.pack_into("<I", out, 0x44 + 4 * (FIRST + n), span[0])
            span[0] += len(raw)
        self.left = sum(b - a for a, b in spans)
        return bytes(out)


if __name__ == "__main__":  # after a reviewed change of the hook sources
    REVIEWED.write_text(listing(), encoding="utf-8", newline="\n")
