# Text tables and EBOOT text (UTF-16LE unless noted)

## Message tables (verified: `tools/dtbl.py` parses all, counts match the headers)
`TABLE_SUB_JP/MESS_TBL.BIN.GZ` members 036-045 and the `PROG_MESS_*.TBL` files (same strings): u32 string
offsets from file start, then `DTBL`, u32 size, u32 count, NUL-terminated strings. Offsets can be rewritten, so
strings can grow. 545 slots including 61 empty slots and five 64- or 70-character name-entry grids (042 indices
16–20). One zero word follows the offset vector. The size counts from the DTBL magic through the final
string. Each empty slot occupies four zero bytes. The archive copies have additional alignment after the table.

m037_053 毒 and m037_054 健康 are never drawn (**verified**): no load of index 53 or 54 follows a fetch of bank 37 in the
EBOOT, and the status screen (0x08856CF0) picks icon 0x1C or 0x1B at (232, 36) from the word at character + 0x14. The
characters are at `*(0x088E4FF4) + 0x3000C`, 0x7C bytes each. Setting that word to 1 in RAM turned the icon purple with no
text on the screen (`work/qa/p6fix/poison/`).

## Record tables (verified: size = 12 + count x record size for every `DTBL` member)
`TABLE/ALL_TBL.BIN.GZ`: monsters, food, armour, items, spells, places, skills, weapons, quests. Fields are
**fixed width** (e.g. item names 20 bytes = 9 characters + NUL, descriptions 44 bytes = 21 + NUL).
`python -X utf8 tools/dtbl.py` lists the explicit field ranges from `dtbl.FIELDS`. Verified on the supported
dump by `tests/test_extract.py` for all 3,071 fields. These are the observed storage spans including zero fill.
The runtime may copy fewer bytes. Test before using the full span. Member 012 contains terrain descriptions
at +44 after a nonzero word. Member 014 contains seven descriptions with CR. Member 003 is a five-byte
binary record, despite a false hit from the old text heuristic.

**Phase 5:** the inventory draws 12 Latin characters in nine UTF-16 slots using paired glyphs in FONT.BIN
([markers.md](markers.md)). Keep the stride. Test the actual pair inventory and other readers before
relying on it across the translation. D4 says engine work before abbreviating.

## EBOOT strings (verified: scan of the decrypted ELF)
- Shift-JIS default names アンジェラ and ピンク appear in three pairs at 0xE1064/0xE1070,
  0xE2E10/0xE2E1C and 0xE2FEC/0xE2FF8. Also five UI fragments (including の and two ／ strings)
  and six save-data strings from 0xE7530. See `test_elf_references` for the 24 addiu sites.
- UTF-16 window controls are in `script/data.tsv`. The kana at 0xA56A2 and 0xA58A2 belong to conversion
  tables at 0xA0E60 and 0xC0E60. For example, word index 0x2422 in the first yields U+3042 and index
  0x3042 in the second yields 0x2422. The actual name-entry grids are in MESS_TBL 042.

## Phase 8 findings (verified in the game)
- r007 (skills): row = 4 * monster + part (head, body, hands, feet). The mimicry pages show the name when the word at
  record + 0x2C is not 0.
- r000 (town quests): u16 +0x78 = 1 for a quest that asks for finds, +0x7A = which one (r025).
- Bank 40 (save texts) is never fetched by code: the PSP's own dialogs replaced it. The name entry screen (bank 42,
  NAME/ICON_TEX) is never opened. `tools/debug/fetched.py` lists the message slots the code reads;
  `docs/text_unshown.tsv` gives the reason for each row the tour could not show.

The XMB title is UTF-8 in PARAM.SFO. See [extraction.md](extraction.md) for coverage and exclusions.
