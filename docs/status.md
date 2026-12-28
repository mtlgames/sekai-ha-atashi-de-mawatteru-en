# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started; phase 0 setup done 2026-12-28). Last build: unmodified copy of the ISO.
- **Done:** repo wiring, ROM hash, emulator selfcheck on the original, `tools/build.py` / `tools/check.py` skeletons, smoke route to the title menu.
- **Next:** recon. First look at the disc (file names only, contents not decoded yet; ISO unpacked to `work/iso/`):
  - `USRDIR/SCR/ALL_CMP_RLS.BIN.GZ` (160 KB): probably the event scripts. `USRDIR/TABLE/ALL_TBL.BIN.GZ` (38 KB) and `USRDIR/TABLE_SUB_JP/*.TBL` (11 files): probably item/monster tables and system messages.
  - `USRDIR/FONT/*.PGF` (5 fonts, 9.8 MB): PGF fonts, so text may be drawn proportionally already.
  - `ICON_TEX*.BIN.GZ` in most folders: menu/graphics textures. `MOVIE/*.PMF`: 2 movies. `ADD_DATA/FIRST.BIN` (8 MB): unknown, maybe a preload copy of other files.
  - `SYSDIR/BOOT.BIN` starts with zeros (no plain ELF header seen); `EBOOT.BIN` is `~PSP` encrypted.
  - Title menu: はじめから / つづきから; title logo, menu entries are graphics.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
