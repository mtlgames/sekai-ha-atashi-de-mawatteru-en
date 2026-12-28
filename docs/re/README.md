# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| containers.md | archives, gzip, FIRST.BIN copies, free space, EBOOT | verified on disc and sampled in game |
| markers.md | phase 5 build, field limits, stress shots, font pairs | signed marker ISO in PPSSPP |
| script.md | event script bytecode (Shift-JIS), offsets, control codes, box limits | verified from disassembly and roundtrip; messages and choices seen in the emulator (debug.md) |
| tables.md | message and record tables, EBOOT strings | verified on disc, runtime limits pending |
| extraction.md | TSVs, codecs, duplicate paths and coverage | verified by tests/test_extract.py |
| font.md | FONT.BIN proportional font | verified |
| tokens.md | EBOOT patch: string tokens, word wrap, condensed letters | verified in cold-boot shots |
| graphics.md | every image and movie with text | verified by eye, sampled on marker tour |
| debug.md | debug tool: warp, string viewer, scene list, emulator facts | verified in the emulator |
