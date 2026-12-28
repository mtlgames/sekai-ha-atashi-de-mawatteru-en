# Marker build and window measurements

From the repo root, with the original disc, the skill and PPSSPPHeadless installed. On a clean checkout
first run the unpack commands in [containers.md](containers.md) and the scene generator in [debug.md](debug.md)
for the two disposable saves. The normal build and identity test still have an unchanged-leaf path.

```
python -X utf8 tools/build.py --marker
python -X utf8 tools/skill.py emu.py build/sekai-atashi_en.iso --out work/qa/marker/smoke --route tools/routes/boot.txt --smoke
python -X utf8 tools/debug/measure.py
python -X utf8 tools/marker_check.py
```

For a single route, append its name to measure.py, e.g. `viewer`, `fresh`, `known`, `goods` or `battle`.
After rebuilding, recapture all proofs. Files stay in work/qa/marker, including ids.tsv, text.tsv and tour/.
Use sheet.py for inspection. The executable and commercial assets stay out of Git.

## Disc verification

- tools/marker.py assigns base-36 IDs in sorted key order. Look up the three digits in ids.tsv.
  Parentheses identify FIRST.BIN, brackets identify the independent archive or system strings, and
  braces identify PROG_MESS. Counter fields use bare IDs, short labels the last two digits, EBOOT
  joiners the last digit and single-glyph units the characters in marker.UNITS. Use the key and
  field together for short forms. These are diagnostics only.
- tools/insert.py rebuilds message offsets and DTBL size, relocates event operands through rls.py,
  checks terminators in fixed fields and updates the UTF-8 SFO length. Only a signed ~PSP goes into
  the ISO. Signing is followed by decryption and a byte comparison with the edited ELF.
- The gate reads the built image and compares all text-bearing leaves, including every duplicate and
  the signed executable, with the expected rebuild from the original. It checks the two glyph tables,
  measures the marker lines by advance, rejects missing or stale shots and runs the skill's boxes.py.
  A screenshot still needs a human to identify its contents. The test checks dimensions and brightness.
- 6,979 keys map to 14,419 physical text slots. Leave the other 866 physical slots from data.tsv
  alone. The window setup codes and keyboard grids are functional data. Keep apparent reserve
  labels, unknown entries and debug sentences available. Absence on one route cannot prove a string unused.

## Writing to these limits

[boxes.tsv](../boxes.tsv) uses the skill's px mode. The first number in each note is the row count per
page or field. tools/layout.py assigns all the groups for a row. Use the smallest applicable budget,
including secondary views. Keep the independent byte limits and all original placeholders. Use a
word wrapper with explicit backslashes where the field permits breaks. The native renderer splits
words, and a one-line prompt shares its next row with buttons. Reserve width for inserted names,
counts, costs, and adjacent button icons. The width check here tests the diagnostic build. Rerun
the layout checks on the actual translation with its variables expanded and composed prompts assembled.

- Style 1 uses a 100 px name and a 348 px body. A 444 px probe wrapped even with %X0004.
  Six 348 px rows advance in two pages of three, clear of the bottom-right arrow. The last row
  of the wider negative test ran into it. Style 7 draws a single 432 px row. Style 3 centres
  the yellow dungeon message. The viewer can force these styles without unlocking a dungeon.
  A choice over 164 px ran past the edge. Use 156 px and never exceed 31 UTF-16 units per option.
- Each event message has a 2,047-unit buffer. The boss marker at s000_00E04 grows to six lines.
  The viewer separately proves the page transition. This is not a stress test of the combined size
  of all English event scripts, the voice timing or every map.
- The 9-unit item field r006_000_000 renders “(0X1) Potion” in the inventory and heading.
  Each of Po, ti and on occupies one 16 px or narrower glyph. This is a small engine experiment.
  Build the final pair set from the translation, prove every new glyph fits, and retest the expanded
  font against RAM limits. Avoid pairing across spaces, controls or substitutions. Names that pass
  through a CP932 conversion need a separate test before using private-use characters.
- The same item or quest can be shown in different layouts. Shop comparison, menu and catalog
  panes have separate limits. For unknown or inaccessible variants use the narrowest observed shared
  pane. Verify concatenated fragments, late unlocks and composed button strips in the later stress
  tour. No PSP shell runs in headless mode.
  The external XMB title uses the matching save-title field as a conservative display target,
  plus its own 128-byte cap. Firmware font metrics and the physical PSP still need testing.

## Cold-boot observations

- The title choices, field messages, equipment and script dialogue all show FIRST.BIN markers.
  A new game uses [005] for the heroine, and reopening its save shows [00D], [00C], [00B].
  Old player-created names and metadata stay Japanese when the save is loaded.
- The bestiary tests discovery bits at *(0x088E4FF4)+0x306D8 (call at 0x0889E718). Set the bits
  before entering, then use Triangle on the model. For the catalog, the getter at 0x0889FC74
  reads the bit-array pointer at *(0x088EB7A4)+0x28. Change it in the disposable session and
  move the cursor to refresh the right page. The question-mark strings in locked lists are real text.
- The load failure path uses the result at 0x0889B36C. The error route forces a negative UI result
  in emulator RAM and shows [00E] in the message utility. It never edits the source save.
- The personal quest pane at 0x08853EE8 reads halfwords starting at *(0x088E4FF4)+0x30188.
  Status 2 shows the requester and description. The first two records give a populated list and
  both right-hand panes in personal/source.png.
- The menu builds the known-spell list from the mask read at 0x0884F444. Supplying all ones
  in RAM shows five pages with costs and the selected spell description on the help strip.
- The message vector lives at *(0x088E4FF4)+0x30724 (pointer). The loading picker at 0x088217D0
  uses bank 44 at vector+0xB0. Its draw routine at 0x088219C4 uses x24 and y214. Holding the
  overlay on the map showed (0DF) in a small white bubble. The right end is at x352.
  All debug writes are confined to the emulator. No debug code is added to the disc.
