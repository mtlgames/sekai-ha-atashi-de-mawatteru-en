platform-psp.md: gim.py has no DXT decoder (GIM formats 8-10): to_rgba fails with a TypeError on a None bpp. PSP DXT5 is 16-byte blocks of colour (indices, c0, c1) then alpha (indices, a0, a1); reorder and decode with Pillow "bcn" 3.
platform-psp.md: a title menu ignored 6-frame circle presses in PPSSPPHeadless (emu.py --mash); 30-frame holds in a route worked.
platform-psp.md: after game.state.load in PPSSPPHeadless this game ignored every button press; boot cold and continue from an in-game save instead.
emulator-qa.md: scene_states.py has no PSP path; a project regen.py with 16x9 grey thumbnails as scene proofs worked (sekai-ha-atashi tools/debug/regen.py).
pipeline.md: zlib level 9 reproduced only 3 of 1265 original DEFLATE streams here. Keep the compressed bytes for unchanged payloads and rebuild size-prefixed gzip names, trailers and parent alignment.
pipeline.md: a nonzero word before the terrain descriptions hid 33 strings from the zero-prefix heuristic. Scan every record column, and accept embedded CR as well as LF.
platform-psp.md: consecutive kana in EBOOT can be JIS conversion maps. Check the inverse mapping before editing. Here the actual name-entry grids are in a message table.
pipeline.md: a dialogue cursor moved left with %X0004 did not widen the wrap limit. Test the wrap separately from the right edge of the frame.
platform-psp.md: loading an old save on a marker ISO still shows Japanese player names and save metadata. Write a fresh save to test the signed EBOOT defaults.
platform-psp.md: PPSSPPHeadless reported "debugger port never opened" on a busy host. Its log said "Memory init failed". Retrying a smaller batch succeeded.
pipeline.md: boxes.py reads a bare header as a data row. Prefix both headers with #.
pipeline.md: fixed-width record fields can hold one private-use character per string: a small EBOOT hook expands it from a pool stored in the font file (docs/re/tokens.md). No abbreviations and no relocated tables were needed.
pipeline.md: Python's \d matches full-width digits. Write [0-9] in regexes for ASCII control codes when the text is Japanese.
pipeline.md: a game's own wrap limit can be wider than the drawn pane. Break the lines in the build when a text is shown in only one window.
translation.md: keep name lists and speaker tables out of script/ when a test globs script/*.tsv; tbl/ is a better home.
translation.md: a review report whose last field is the complete new line can be turned into a fix TSV by script; keep the backticks around the line, or leading spaces are lost.
emulator-qa.md: a debug warp by file offset breaks once translated text moves the script. Find the instruction by its index in the original script and use that index in the loaded one (tools/debug/drive.py).
graphics.md: credits burned into a scrolling movie can be redrawn: rebuild the background from frames where the letters are elsewhere, keep frames on disk, not in memory, and re-encode only the changed GOPs (tools/gfx_movie.py, tools/pmf.py).
translation.md: after a story pass, re-checking only the changed lines does not renew a chapter verdict. Leave Minors for the polish list, fix Critical/Important, and re-read the whole changed chapter.
pipeline.md: before fighting for pixels on a short status label, check that the game draws it at all: poke the flag in RAM and look (here the status screen uses an icon).
translation.md: a story re-read after polish fixes always returns new Minor notes. Cap the fix rounds up front, then waive the rest with a reason, or the phase never ends.
pipeline.md: a range check that allows whole directory records and sector allocations passes stray writes; allow only the changed fields, check their values and zero padding, and have iso9660.patch log its writes for romdiff.py --writes.
platform-psp.md: keystone assembles MIPS `jal label` with a wrong target; pass the absolute address.
emulator-qa.md: PPSSPP has no Lua, but a stub in unused code space can log every drawn string with x, y to RAM; the tour empties the buffer (tools/debug/textlog.py). It gives coverage, overlaps and widths without reading a picture.
emulator-qa.md: PPSSPP's debugger has memory.breakpoint.add: counting (pc, ra) of the reads of a texture's entry shows which screen draws a picture nobody has seen (tools/debug/tour_scenes.py readers()).
emulator-qa.md: coverage by string misses whole screens whose strings also appear elsewhere. Compare the x, y constants of every text call in the code with the positions the tour logged (tools/debug/unseen_calls.py): it found six unseen layouts and a real overlap.
pipeline.md: one record table can be shown in two windows; the width gate holds one limit per text group. Rows in a second, narrower window need a limit of their own.
pipeline.md: with a word-wrap hook that measures "word + space", the last word has no space and escapes the check.
emulator-qa.md: a scene that forces a state must check that the strings it is about were drawn (coverage per scene), else it passes on the wrong screen.
emulator-qa.md: `timeout` around an emulator run looks like a crash of the game, and a hung emulator keeps the ISO open: the next build fails with PermissionError.
platform-psp.md: menus may draw from a loader thread with a 4 KB stack; a text hook with a big stack buffer must be checked there.
emulator-qa.md: tour workers that each read the disc hold 650 MB; read it once in a process of its own and hand over what is needed.
emulator-qa.md: `vqa.py --jp` pairs of 12-tile sheets come back "unreadable at sheet scale": pair only small sheets, or compare the flagged tiles yourself.
emulator-qa.md: a text log proves a string was drawn, not that a shot shows it: a loading bubble was "covered" in every scene and visible in none.
platform-psp.md: a pane may be cleared one column short of its width; ink in the last column then stays on every later entry. Look for the same mark on many shots.
emulator-qa.md: a second independent review pass found defects the first one missed (a name in the credits against the script); it costs about ten minutes for 500 sheets.
pipeline.md: a small edit in a nested gzip can fail patchaudit. Preserve the inner slot size and splice only the enclosing DEFLATE blocks with Z_BLOCK boundaries and a matching 32 KiB history.
emulator-qa.md: play.py resumed PPSSPPHeadless qa-4 states on the same English build with 20-frame button holds, despite earlier short presses being dropped.
platform-psp.md: Z_SYNC_FLUSH leaves a legal empty stored block that crashed this game's inflater on dungeon entry. Use a one-byte stored block at each join and test the load in-game.
