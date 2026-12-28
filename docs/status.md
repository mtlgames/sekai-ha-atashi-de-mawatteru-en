# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build: byte-identical Japanese ISO, title menu smoke passed.
- **Done:** phase 0 (setup), phase 1 (recon: `docs/re/`, check `python -X utf8 tools/recon_check.py`). Script format
  fully parsed and rebuildable (`tools/rls.py`, 3726 strings); tables (`tools/dtbl.py`); font (`tools/fontbin.py`,
  proportional, has ASCII); graphics survey (`docs/re/graphics.md`).
- **Done (phase 2):** debug tool, `docs/re/debug.md`. `python -X utf8 tools/debug/regen.py` (~12 min) reaches 34
  scenes from cold boots, all four chapters and the credits included; `tools/debug/viewer.py` shows any event
  string in the game's box. Gaps: dungeons and boss battles not reached, table strings not in the viewer, no save
  editor (details in debug.md).
- **Done (phase 3):** `python -X utf8 -m pytest -q tests/test_identity.py` rebuilds 492 files directly from the
  dump, checks 2675 leaf paths and compares the entire ISO byte for byte. `tools/build.py` takes a leaf callback
  in `build_image`. Keep the unchanged callback in the test when wiring in edits. See `docs/re/containers.md`.
- **Done (phase 4):** `python -X utf8 -m pytest -q tests/test_extract.py` passed all six tests against the dump.
  6,979 text rows plus 419 data rows in `script/`, 15,285 physical slots including duplicates. See
  `docs/re/extraction.md` for keys, codecs, data exclusions and scan limits. `tools/extract.py` reads directly
  from the ISO. The EBOOT kana maps are conversion tables, the keyboard grids are in MESS_TBL 042.
- **Next (phase 5):** make the marker build using `extract.sources()`, re-sign the EBOOT, boot cold, verify
  live copies, classify any non-text, measure each box in-game and run the boxes.py width gate.
- **Open risks (phase 5):** record-table names are fixed width (item names 9 characters), see
  `docs/re/tables.md`; text wraps by glyph, not word, so English needs explicit `\` breaks; which disc copy the
  game reads (FIRST.BIN is a guess); ED.PMF credits need a video re-encode.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
