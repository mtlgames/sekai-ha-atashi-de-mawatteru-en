# Containers, compression, free space

## Archive format (verified by `tests/test_identity.py` on the supported dump)
Each of the 410 archives starts with u32-LE member offsets and a final offset equal to the archive length.
Zeroes pad the table to the first member, sometimes with no padding at all. Repeated offsets are empty slots.
Members and table use the same alignment. The largest common power of two dividing the offsets is 32 for
404 archives, 16 for EVENT.BIN (both copies), EVENT2.BIN and VL.BIN, and 64 for TOWN_BACK.BIN and member 1
of TITLE/ICON_TEX.BIN.GZ. These alignments reproduce every offset, including nested archives.

The 1265 gzip streams have a filename of the form `<decimal inflated size>_<name>`. Top-level streams end
at EOF. Nested streams have zero padding to the container alignment. The payload may itself be an archive.
`arc.repack` inflates each stream, rebuilds the payload, writes the filename size, CRC and trailer size, and
regenerates padding in the parent. It retains the original DEFLATE bytes when the rebuilt payload matches.
For changed data it uses raw zlib level 9. Tests cover nested growth, alignment, empty slots and sibling data.

### Dungeon icons

In the four `DUNGEON/ROOM_MDL*.BIN.GZ` files a single 608-byte icon changes in member 129.
Recompressing each whole file put enough unchanged model data into the patch to fail the release audit.
`arc.ROOM_BLOCKS` records block boundaries from zlib inflate with Z_BLOCK on the pinned disc.
At a block boundary (data_type bit 7), the bit offset is total_in × 8 minus the low three bits of
data_type. Choose a boundary before member 129, then the first byte-aligned boundary at least 32 KiB
past that member. Keep the member's original padded size so the table and following members stay put.
`room_gzip` checks both the shared history and the entire unpacked result. `test_room_icon_reuses_compressed_models`
checks the copied blocks, offsets and all leaves in each file.

The game's decoder needs nonempty stored blocks. With empty blocks at both joins desktop zlib
verified every byte, but the game crashed on entry to the dungeon. Both `dungeon` and `floors`
pass with a one-byte stored block at each join. Keep those cold boots in the release checks.

`python -X utf8 tools/arc.py x work/unpacked` extracts the 2675 leaves. The build reads the dump directly
and calls `edit(path, data)` with the same USRDIR-relative paths. Each copy has its own path. Return bytes
for each leaf. Raw members include their original padding. The ISO writer replaces all 492 USRDIR files
outside AT3, PMF and PRX, preserving those three formats and the rest of the disc in place.

## Where the game reads from
- `USRDIR/ADD_DATA/FIRST.BIN` holds copies of ALL_TBL, MESS_TBL, ALL_CMP_RLS, dungeon data, FONT.BIN, EVENT.BIN,
  CARD.BIN and several texture packs. **Verified** byte-identical for the table members (235 of its 240 leaf files
  also exist elsewhere on the disc).
- **Observed in phase 5**: the title and field commands, record names, and events draw the parenthesized
  IDs from FIRST.BIN. Square brackets mark the loose archive and braces mark PROG_MESS. This doesn't prove
  that later paths never switch copies. Write all copies including both fonts. See [markers.md](markers.md).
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
