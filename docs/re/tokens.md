# String tokens, word wrap and condensed letters

Code: `tools/strtokens.py` (EBOOT hooks and pool), `tools/english.py` (what is tokenised), `tools/fontbin.py`
(`condensed`). Proof shots: `work/qa/pilot/`, cold boots of a sample build.

## Why
Record tables (items, monsters, spells ...) have fixed fields of 9 to 121 UTF-16 units, and the game wraps their
descriptions by character. Both rule out full English. The files keep their size and layout.

## Tokens
- A private-use character U+E000+n stands for a whole string. Fields hold one token (names) or one token per word
  (descriptions, the word with its trailing space).
- The strings are in FONT.BIN's glyph offset table (0x44, 65,536 u32), in the entries of characters the game never
  draws: U+A0C0-DFFF and U+3400-4DFF, about 90 KB. An entry is the width in pixels (u32), the UTF-16 text, a zero,
  padding to 4 bytes. The token's own table entry holds the offset of its pool entry.
- The font loader (0x08896680) adds the font's address to every nonzero u32 of the table, pool words included. The
  stub subtracts it again.
- Three entry points expand tokens into a stack buffer (500 units) before running the original code: blit 0x08896C58,
  line measure 0x0889723C, text measure 0x0889732C. Their first two instructions become `j stub; nop`.
- Stack: a stub needs 0x420 bytes. Menus also draw from a loader thread with only 4 KB (created at 0x08820A2C, block
  0x09F9C400). Entered at sp 0x09F9D1F0-0x09F9D240, it was never written below 0x09F9CD00: over 2 KB stay free.
  `textlog.py` stops a tour when a token is drawn with less than half of that stack left.
- The stubs live at 0x088C0000, inside the JIS to UTF-16 table (0x088A4E0C), at indexes no JIS X 0208 code reaches.
  `patch_elf` stops if that range isn't zero.

## Word wrap
0x0881B0CC compares the pen (state+8) with the limit (state+0x38, 16 px short of the pane) before each character. For
a token the hook adds the word's width, less 8 px (`SLACK`: of the 16 px + the 8 px space, the rest keeps ink off the
border and inside the 159 columns the game clears; ink in the 160th stays on the pane). The last word of a text has no space after it; the build gives it one, else it escapes that check.

## Condensed letters
U+A000-A05F are the ASCII glyphs at 68 percent width, appended to the font. `english.fitted` and `english.tokenise`
use them for record names, descriptions and message-table lines that are too wide for the tightest window they are
shown in. Event text (Shift-JIS) can't use them. U+A060-A0BF are a second set at 58 percent, which `fitted` takes only
when the first is still too wide ("Weapon" in the 40 px gear list, three monster names in the mimicry title).

The advance of ’ (the mark on the fake crests) is 7 px, not 16: its ink is 5 px wide, and the full cell left a gap
before the period or quote behind it. One byte of the glyph's header, in `english.with_condensed`.

## Positions changed in the code
`strtokens.SINGLE` lists single instructions with a new x: the element names of the item catalog and the monster's name
on the mimicry page, which stood too close to the label or number before them. `verify_build.py` accepts these words only.

## Rows with a limit of their own
`english.SPECIAL` narrows rows that a second, smaller window shows too (skill names on the mimicry pages, quest names on
the page of a find). The width gate knows one window per text group, so such rows were found in the game only:
`tools/debug/overlap.py` (texts that run into each other) and `tools/debug/unseen_calls.py` (screens no scene opened).

## Event dialogue
`english.compose` wraps to 348 px and pages by three lines. The speaker's name is colour 6 (`%C006`), the speech colour
0. Palette of `%C`: 0 white, 1 yellow, 2 white, 3 grey, 4 red, 5 green, 6 orange, 7 pink. The speech starts at x 108,
or right of a wider name (`%X`); a name over 161 px gets a line of its own.
