# Event script (.rls) and message text

Source: the five members of `USRDIR/SCR/ALL_CMP_RLS.BIN.GZ` (`python tools/arc.py x work/unpacked`).
Parser and rebuilder: `tools/rls.py`; tests: `tests/test_rls.py`. Addresses are RAM addresses in the decrypted
EBOOT (`work/EBOOT.ELF`, fixed load address 0x08804000).

"verified (test)" = the parser/rebuild tests; "verified (code)" = read from the disassembly, not yet seen running.

## File layout (verified: all five files parse to the last byte, identity rebuild is byte-exact)

| Offset | Content |
|---|---|
| 0x00 | 8 u32 entry words: word 0 = 0x38 (thread entry), words 1-7 = 4, 8, .. 0x1C (empty slots) |
| 0x20 | file size rounded up to 16; 0x24-0x2F zero |
| 0x30 | code: `05 00000038` (goto 0x38), then the program from 0x38 |

The whole file after 0x30 is one linear instruction stream: u32 opcode, then operands. No data sections, no
string pool: text is inline. Instructions are 4-byte aligned.

## Pointers (verified (code); test: every offset lands on an instruction start)

Every reference is a u32 **file offset**; the game adds the file's load address (array at 0x089BD998, one per
script). The header words are relocated at load by 0x08819828. There are no relative offsets. So changing a
string's length means rewriting every offset operand after it, plus header word 8. `rls.py` does this.

Offset operands: `05`-`0B` jumps, `0D` variable, `12` call, `40`, `52` (word 0); `17` (word 1);
`27` `28` `2A` `41` `51` (word 1); `4B` (word 2); `4F` (word 1, 0 = none); the word after each `26` choice
(its branch, 0 = unused); map objects `35` `36` `37` `39` (word 1) and `38` (word 3): the script the object runs.
`0C` `0E` `0F` `10` `11` can address variables inside the file; no shipped script uses them.

## Opcodes (dispatch table 0x088E6E48, interpreter 0x0883D7B8; verified (code), word counts verified (test))

W = number of operand words. Meanings marked ? are guesses.

| Op | W | Meaning |
|---|---|---|
| 00 01 03 | 0 | nothing |
| 02 | 1 | skips its operand |
| 04 | 0 | yield (end of this frame's step) |
| 05 / 06-0B | 1 | goto / conditional goto on the accumulator |
| 0C | 3 | type, indirect, value: compare/subtract into accumulator |
| 0D | 1 | store accumulator to variable |
| 0E-11 | 4 | variable arithmetic (random?, set, add, subtract) |
| 12 / 13 | 1 / 0 | call (depth 2) / return |
| 14 15 16 | 0 | nothing / nothing / call 0x088198BC |
| 17 | 2 | random number into variable |
| 18 19 1A | 3 | flag index, indirect, value: subtract / set / add |
| 1B 1C | 2 | compare flag with value / swap flags |
| 1D | 2 | start a thread running another script |
| 1E 1F 20 | 2 | thread flag bits |
| 21 / 22 | 1 / 0 | set / clear speaker (voice or portrait?) |
| 23 / 24 | 1 / 0 | set / restore a second speaker setting |
| **25** | 1 + string | show message (observed window styles: 1, 3, 7) |
| **26** | 3 x (string, word) | choice menu: text and branch offset of each |
| 27 28 2A | 2 | give item / take item / pay money, with a failure branch |
| 29 2B | 1 | 2B: background picture; 29: item or screen command? |
| 2C 33 34 | 2 | 2C: state of a personal quest (2 = open, 4 = done); 33 34: set a table entry |
| **2E** | 1 | open a shop: 0-3 town shops and inn, 5 plaza stall, 9 small village's inn with items; 4 is unused |
| 2D 2F 31 | 1 | message window position/style, flags, wait |
| 30 | 0 | drop the message pointer |
| **32** | string | point the message at this inline string (unused by the shipped scripts) |
| 35 / 36 | 31 / 32 | map object definitions |
| 37 / 38 / 39 | 30 / 34 / 29 | map object definitions |
| 3A 3B 3C 3D 3E | 1 | close the message (its mode) / add to the PP maximum / learn a field Pout / accept a town quest / travel to a place |
| 3F | 3 | shop or table entries? |
| 40 | 1 | jump if a list is empty |
| 41 | 2 | pay, with a failure branch |
| 42 46 47 4D | 0 | flags |
| 43 45 48 49 4E | 1 | 45: goods list of the next shop; the others: settings |
| 44 4A 4C | 2 | settings |
| 4B | 3 | jump if item not held? |
| 4F | 3 | boss battle (word 1: script to run afterwards) |
| 50 | 4 | write one field cell |
| 51 52 | 2 / 1 | conditional jumps on story flags |

## Strings (verified (test): 3726 strings, all decode as cp932)

Shift-JIS, NUL-terminated, zero-padded to the next 4-byte boundary. 3474 messages (op 25), 84 choice menus
(op 26, up to 3 choices, unused ones empty).

Before use the game converts them to **UTF-16** (0x0882B614, Shift-JIS table decoder; verified (code)):

| Text | Copied to | Limit (verified (code)) |
|---|---|---|
| message (op 25) | 0x089BB998 + thread x 0x1000 | 0x1000 bytes = **2047 characters** (longest original: 1189) |
| each choice (op 26) | 0x089BB818 + thread x 0xC0 + i x 0x40 | 0x40 bytes = **31 characters** (longest original: 9) |

ASCII needs no special handling to be stored: the scripts already mix ASCII codes into Shift-JIS. Whether the
font draws half-width Latin glyphs with proportional advance is **not yet verified** (needs the marker build).

## Message routine

- 0x0881A6DC: typewriter over the UTF-16 string (window structs at 0x08925224, 0x14C bytes each; current
  pointer at 0x08925218). Set up by 0x0881A6A4(window, text, style).
- 0x0881A38C: measuring pass. The message window calls it with maximum width 0x1C0 (448 px), counts lines and
  picks one of three window heights (1, 2, 3+ lines). It **wraps by glyph** when a line passes the width (no
  word wrap), so English needs explicit breaks. verified (code); the draw pass's own wrap rule: guess, same.
- Glyph widths come from 0x0881D440 (guess: the advance of the loaded font).

| Char | Effect (verified (code)) |
|---|---|
| `\` or LF | line break. Leading breaks are ignored; breaks followed only by spaces/breaks at the end are dropped |
| CR | ignored |
| `%` + letter + digits | control code; handler table 0x088E57FC, digit counts 0x088E58CC (pairs: upper, lower) |

Codes used by the scripts (scripts 8802 x `%X`, 4401 `%n`, 925 `%T`, 519 `%w`, 328 `%s`, 88 `%C`):

| Code | Digits | Effect | Handler |
|---|---|---|---|
| `%X0004` / `%X0108` | 4 | set the cursor x (name column / text column); ends name mode | 0x0881C110 |
| `%n` | 0 | name mode: following glyphs do not count toward the word width | 0x0881C5F4 |
| `%Tddd` | 3 | typing delay per character | 0x0881BF5C |
| `%wddd` | 3 | pause ddd frames | 0x0881C6E0 |
| `%sddd` | 3 | insert string slot ddd (party names, `%s000` = heroine; variable length) | 0x0881C608 |
| `%Cddd` | 3 | text colour | 0x0881B770 |

EBOOT strings also use `%A` `%W255` `%Y0090` `%L08` `%R13` (window layout). Digit counts of all letters:
upper B1 C3 D4 E3 F1 G2 H4 I1 J3 L2 O3 P3 R2 S1 T3 V2 W3 X4 Y4; lower d3 f3 g1 k2 l2 s3 w3 x4 y4.

A message has the form `%X0004%n<name>%X0108「<text>」\`; the name column is 104 px wide (x 4 to 108), which an
English name must fit (widening it = changing `%X0108` in every message, which the rebuild allows).
Original body lines are at most 34 full-width characters, almost all 22 or fewer.

## Measured
See [markers.md](markers.md) for the FONT.BIN test and [boxes.tsv](../boxes.tsv) for widths. A plain
style-1 line still wraps near 360 px with the cursor explicitly reset to x4. Keep the narrower budget.
