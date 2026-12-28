# Font

## FONT.BIN draws the dialogue (verified: `tools/fontbin.py` renders the first message glyph for glyph like the
## in-game shot of the new-game intro)
`USRDIR/FONT/FONT.BIN.GZ` (also in FIRST.BIN): proportional bitmap font keyed by UTF-16 code.
- 0x00: 16 RGBA palette entries; 0x40: u16 cell width 16, height 20; 0x44: 65536 u32 glyph offsets (0 = none).
- Glyph: 8-byte header (w, h, x offset, y offset, advance, 3 more), then w x h 4bpp pixels, no row padding.
- 7601 glyphs, all 95 ASCII. Advances: `i` 5, `.` 5, space 8, `e` 11, `a` 12, `m` 14, `W` 15.

So Latin text is already drawn proportionally and no VWF hack is needed. The ASCII glyphs are wide (about 11 px
a letter, roughly 40 per 448 px line); narrowing them in FONT.BIN is the cheap way to gain room (phase 5).

The PGF fonts (`FONT/*.PGF`, `MODULE/LIBFONT.PRX`) are for something else or unused (**guess**).
