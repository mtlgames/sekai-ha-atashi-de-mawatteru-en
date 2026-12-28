# Containers, compression, free space

## Archive format (verified: `tools/arc.py` walks every disc file; `tools/recon_check.py`)
u32-LE member offsets padded to 16 bytes, then the members. Offset 0 ends the table. Members are often gzip
(with the original file name in the gzip header) and may be archives again. Top-level `.BIN.GZ` files are one
gzip stream holding an archive. `python -X utf8 tools/arc.py x work/unpacked` extracts everything.

## Where the game reads from
- `USRDIR/ADD_DATA/FIRST.BIN` holds copies of ALL_TBL, MESS_TBL, ALL_CMP_RLS, dungeon data, FONT.BIN, EVENT.BIN,
  CARD.BIN and several texture packs. **Verified** byte-identical for the table members (235 of its 240 leaf files
  also exist elsewhere on the disc).
- **Guess** (no path string in the EBOOT names SCR/, TABLE/, TABLE_SUB_JP/ or FONT/): the game reads those from
  FIRST.BIN only. The build writes every copy anyway. Prove which copy is live with the marker build (phase 5).
- Paths the EBOOT does open: FIRST.BIN, TITLE/, TOWN/TOWN_BACK.BIN, WMAP/, EVENT/EVENT2.BIN, FIELD/, BATTLE/,
  BATTLE_EN_PACK/, DUNGEON/ROOM_MDL*, MOVIE/, SOUND/, MODULE/.

## Free space
Nothing has to fit in place. `iso9660.patch` moves a file that grew to the end of the image; gzip members and
archive offsets are rewritten on rebuild. Unverified limit: FIRST.BIN is loaded into RAM, so check its load
buffer before growing it much (phase 5).

## EBOOT
`SYSDIR/EBOOT.BIN` is `~PSP` encrypted; `python -X utf8 tools/decrypt_eboot.py` writes `work/EBOOT.ELF`
(**verified**: decrypts with pyeboot; fixed-address ET_EXEC at 0x08804000, no relocations; file offset =
address - 0x08804000 + 0x54). `SYSDIR/BOOT.BIN` is zero-filled. `tools/mipsdis.py` disassembles it.
