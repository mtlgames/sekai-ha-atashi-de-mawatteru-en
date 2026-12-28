# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Last build: byte-identical Japanese ISO, title menu smoke passed.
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
- **Next (phase 4):** extract script, tables and other text to the repo format. Test byte-exact encode/decode
  roundtrips and coverage of all text ranges, including duplicate disc locations.
- **Open risks (phase 4/5):** record-table names are fixed width (item names 9 characters), see
  `docs/re/tables.md`; text wraps by glyph, not word, so English needs explicit `\` breaks; which disc copy the
  game reads (FIRST.BIN is a guess); ED.PMF credits need a video re-encode.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
