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
