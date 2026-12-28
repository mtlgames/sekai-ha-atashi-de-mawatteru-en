# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (not started). Last build: unmodified copy of the ISO.
- **Done:** phase 0 (setup), phase 1 (recon: `docs/re/`, check `python -X utf8 tools/recon_check.py`). Script format
  fully parsed and rebuildable (`tools/rls.py`, 3726 strings); tables (`tools/dtbl.py`); font (`tools/fontbin.py`,
  proportional, has ASCII); graphics survey (`docs/re/graphics.md`).
- **Done (phase 2):** debug tool, `docs/re/debug.md`. `python -X utf8 tools/debug/regen.py` (~12 min) reaches 34
  scenes from cold boots, all four chapters and the credits included; `tools/debug/viewer.py` shows any event
  string in the game's box. Gaps: dungeons and boss battles not reached, table strings not in the viewer, no save
  editor (details in debug.md).
- **Next (phase 3):** identity build: unpack and repack every archive the build will touch (`tools/arc.py` needs a
  packer), rebuilt ISO byte-identical as a test.
- **Open risks (phase 4/5):** record-table names are fixed width (item names 9 characters), see
  `docs/re/tables.md`; text wraps by glyph, not word, so English needs explicit `\` breaks; which disc copy the
  game reads (FIRST.BIN is a guess); ED.PMF credits need a video re-encode.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
