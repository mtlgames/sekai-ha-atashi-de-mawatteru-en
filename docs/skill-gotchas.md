platform-psp.md: gim.py has no DXT decoder (GIM formats 8-10): to_rgba fails with a TypeError on a None bpp. PSP DXT5 is 16-byte blocks of colour (indices, c0, c1) then alpha (indices, a0, a1); reorder and decode with Pillow "bcn" 3.
platform-psp.md: a title menu ignored 6-frame circle presses in PPSSPPHeadless (emu.py --mash); 30-frame holds in a route worked.
