# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). Last build is a diagnostic marker ISO. Signed EBOOT and cold boot passed.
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
- **Done (phase 5):** `python -X utf8 tools/marker_check.py` verified 6,979 IDs across 14,419 physical text
  slots, 54 groups and 39 proof screens. `boxes.py` reported zero problems. See `docs/re/markers.md` for the
  signed build, cold boots, RAM probes and limits. Rebuilding requires fresh shots. Sampled menus and events read
  FIRST.BIN. `tools/build.py --marker` wrote `build/sekai-atashi_en.iso` (SHA-1
  `f9cf0381ff46fcfef86a2436128b7e1a7095e049`). Without that flag the build is still the identity build.
- **Next (phase 6):** use `docs/boxes.tsv`, `tools/layout.py` and `tools/fontbin.py` to set up batches,
  word wrapping and glossary checks before dispatch. Translate script and graphics, run independent reviews
  including story review, and wire the phase-6 check. See `docs/re/graphics.md` and `docs/decisions.md`.
- **Open risks:** paired glyphs proved a 12-character label in a 9-unit inventory field. Test the final pair
  set, other readers and RAM usage. Check composed prompts, names, variable widths and late-game layouts in
  English. XMB metadata uses the save-title budget as a proxy. ED.PMF needs a video re-encode.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
