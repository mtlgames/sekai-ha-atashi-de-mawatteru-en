# Text extraction

Run `python -X utf8 tools/extract.py --out work/fresh` from the repo root. Choose an empty destination.
The extractor checks the dump hash and reads the ISO directly. Its temporary decrypted EBOOT is discarded.
It refuses to overwrite existing TSVs. Run `python -X utf8 -m pytest -q tests/test_extract.py` to compare
all checked-in source columns with a fresh extraction and check each physical copy.

## Translation files

The 33 translation TSVs under `script/` contain 6,979 rows. Edit only `en`. Read as UTF-8, one entry per
line, split on tabs without CSV quoting or whitespace stripping. Empty columns are significant.
`offset` is hexadecimal relative to the original leaf, ELF or SFO. `bytes` is the decimal **original**
slot size including terminator and padding. Use measured box widths for layout. The optional speaker
is copied from an explicit `%n…%X0108` name in the same line. It stays in `jp` too.

| Key | Original location | Text rows | All slots | Copies |
|---|---|---:|---:|---:|
| sNNN_hex | SCR/ALL_CMP_RLS.BIN.GZ, member and byte offset | 3,695 | 3,726 | 2 |
| mNNN_iii | TABLE_SUB_JP/MESS_TBL.BIN.GZ, member and zero-based message | 479 | 545 | 3 |
| rNNN_iii_ddd | TABLE/ALL_TBL.BIN.GZ, member, zero-based record and decimal byte column | 2,787 | 3,071 | 2 |
| eHex | decrypted EBOOT file offset | 17 | 55 | 1 |
| xmb_title | PARAM.SFO TITLE | 1 | 1 | 1 |

`extract.sources()` yields all physical paths for each source, the canonical bytes and its ordered slots.
The archive copies are in ADD_DATA/FIRST.BIN members 002, 001 and 000 respectively. Each message table
also has a PROG_MESS file named by `extract.PROG`. The standalone copy ends at the logical table size.
Rebuild every copy. The six default-name strings have separate IDs, so keep their spellings in sync.

The table codec in `tools/tbl.py` comes from the translation skill. Tables in `tbl/` cover observed
characters and printable ASCII. Event and EBOOT text use CP932, DTBL and window controls UTF-16LE,
XMB UTF-8. Keep literal backslashes, percent codes, leading and trailing spaces. Actual line feeds and
carriage returns are written as `{lf}` and `{cr}`. Three single bytes after Memory Stick in the save prompts
are preserved as `[FE]`. Keep the printf conversions in order.

`script/data.tsv` has a separate header without jp/en. It records 138 empty slots, 238 literal zero
placeholders in records, 38 pure window control strings and five name-entry keyboards. Preserve them on
insert, including keyboard spacing. The keyboards are input choices. Their tab artwork is a graphics task.
Repeated descriptions, reserve names, debug strings and punctuation remain available for marker testing.

## Verification and limits

- The test decodes and re-encodes all 15,285 physical slots, reconstructs their padding and compares
  the containing files. Event operands are walked through EOF. Every decoded branch lands on an instruction.
  RLS uses 01 fill after the NUL, with two NULs for empty choices. Message ranges cover the whole pool.
  Record tests check strides, terminators, zero tails and the remaining binary columns.
- An unmasked scan checks all 2,675 USRDIR leaves plus the ELF and SFO for six known names and runs
  of at least four distinct kana in CP932 and UTF-16LE. Non-text matches are conversion tables, PGF maps,
  GIM source filenames, image pixels and two voice samples. The test pins the exceptions.
- This cannot establish which copy is loaded or how much field space the engine uses. Short isolated
  strings, code-generated text, images, movie frames and excluded media/modules need separate checks.
  Use the marker tour and [graphics survey](graphics.md) for those. No English was inserted in phase 4.
