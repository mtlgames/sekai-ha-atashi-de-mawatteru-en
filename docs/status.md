# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Last build: unmodified copy of the ISO.
- **Done:** phase 0 (setup), phase 1 (recon: `docs/re/`, check `python -X utf8 tools/recon_check.py`). Script format
  fully parsed and rebuildable (`tools/rls.py`, 3726 strings); tables (`tools/dtbl.py`); font (`tools/fontbin.py`,
  proportional, has ASCII); graphics survey (`docs/re/graphics.md`).
- **Next (phase 2):** debug tool. Script VM and opcodes are in `docs/re/script.md`; look for a warp through the
  event tables, or RAM/save editing with `psp.py`. `tools/routes/newgame.txt` reaches the intro dialogue from a
  cold boot (title accepts circle only when held about 30 frames).
- **Open risks (phase 4/5):** record-table names are fixed width (item names 9 characters), see
  `docs/re/tables.md`; text wraps by glyph, not word, so English needs explicit `\` breaks; which disc copy the
  game reads (FIRST.BIN is a guess); ED.PMF credits need a video re-encode.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
