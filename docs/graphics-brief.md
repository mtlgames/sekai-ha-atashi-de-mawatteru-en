# Graphics brief - Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess (PSP)

You redraw Japanese text drawn as graphics in English for a fan patch. Work only on the group named in your dispatch.
Do all the drawing yourself; do not dispatch subagents. Run Python as `python -X utf8`, from the repo root. Read files
over ~4 KB in parts. Write files with your file-write tool, never a shell heredoc or a rewriting script.

## Read first
1. `work/gfx/<group>.txt` - your rows: image keys, the Japanese, the English, hints.
2. `tools/gfx.py` (docstring and `encode`) - the pipeline. It decodes the image from the dump, calls your
   `tools/gfx_<group>.py`, and writes it back with the original palette. `tools/typeset.py` draws text and inpaints.
3. `docs/fonts.md` and `fonts/` - the only fonts you may use. No system fonts, no glyphs of the game's font.

## You write only
`tools/gfx_<group>.py` with `draw(key, image) -> image` (RGBA, same size) and `rects(key) -> [(x, y, w, h)]` (all you may
change), and `gfx/<group>.tsv` if you keep texts in a table. If you think a shared file must change, say so in your
report. Don't run the build or an emulator, and don't commit. Never save original art into the repo; scratch goes
under `work/gfx/`.

## Style
- Match the original's colours, outline, glow and position. Remove the Japanese by restoring the background: flat areas
  and gradients exactly, repeating patterns from a clean repeat of the same pattern, art with `typeset.inpaint`.
- Full words. Condense (`xscale`) or use the narrow font before abbreviating; if it still doesn't fit, report it.
- One font, size and fill per kind of label. At 11 px and below draw without antialiasing.
- The changed pixels take the nearest colour of the image's own palette, so use the colours the original text used.
- An atlas is cut into sprites by the game: never move a label out of the area the Japanese one occupied.

## Check every image
- `python -X utf8 tools/gfx.py preview <group>` prints `ok` for every key and writes work/gfx/out/<group>/<key>.jp.png
  and .en.png (after encoding, as the game shows them).
- `python -X utf8 tools/skill.py sheet.py EN.png --compare JP.png --zoom 3 --out work/gfx/<name>.png`, then look at it
  with Read: every letter readable, nothing left of the Japanese, no smudge or hole in the background.
Redraw until it looks like the original artist did it.

## Report (your final message)
Rows done; rows not done and why; what you are unsure of; changes you need in shared code.
