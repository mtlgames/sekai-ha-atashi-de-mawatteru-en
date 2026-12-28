# Text tables and EBOOT text (UTF-16LE unless noted)

## Message tables (verified: `tools/dtbl.py` parses all, counts match the headers)
`TABLE_SUB_JP/MESS_TBL.BIN.GZ` members 036-045 and the `PROG_MESS_*.TBL` files (same strings): u32 string
offsets from file start, then `DTBL`, u32 size, u32 count, NUL-terminated strings. Offsets can be rewritten, so
strings can grow. About 600 strings: menus, battle, shop, dungeon, save/load, loading tips, title.

## Record tables (verified: size = 12 + count x record size for every `DTBL` member)
`TABLE/ALL_TBL.BIN.GZ`: monsters, food, armour, items, spells, places, skills, weapons, quests. Fields are
**fixed width** (e.g. item names 20 bytes = 9 characters + NUL, descriptions 44 bytes = 21 + NUL).
`python -X utf8 tools/dtbl.py` lists record sizes and text fields per table; the field list is a heuristic
(**guess**), to be confirmed per table in phase 4.

**Open for phase 5:** English does not fit 9-character names. Options: find each table's record stride in the
EBOOT and widen it, or move the names to a new offset-indexed table read through a hook. D4 says engine work
before abbreviating.

## EBOOT strings (verified: scan of the decrypted ELF)
- Shift-JIS: the names アンジェラ (0x0E1064) and ピンク (0x0E1070); save-data strings from 0x0E7530 (play time,
  play data, game title, load-failure and no-memory-stick messages).
- UTF-16: the name-entry grids (hiragana 0x0A56A2, katakana 0x0A58A2, then Greek and symbols). The name-entry
  screen already has Latin and accented tabs (GIM 1765_0).

No Japanese strings were found in other disc files (all unpacked leaves scanned for Shift-JIS and UTF-16 kana).
