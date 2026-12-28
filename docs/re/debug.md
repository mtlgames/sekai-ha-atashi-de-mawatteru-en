# Debug tool (`tools/debug/`)

`python -X utf8 tools/debug/regen.py` reaches every scene from a cold boot (no user save): a new game is played to
the world map and saved, the field save is made from it, then each scene boots in parallel. A scene passes when its
last screen matches `tools/debug/proofs.tsv` (16x9 grey thumbnail); the string viewer is checked through the
game's message buffer. Sheet of all proof shots: `work/qa/scenes/sheet.png`. After a change that moves a screen,
look at the sheet, then `--record`.

| Part | What it does |
|---|---|
| `drive.py` | one PPSSPPHeadless session driven by commands (route steps, taps, shots, `warp HEX`) |
| `scenes.py` | the scene list: title, prologue, menus, town, shops, inn, bestiary, field, battle, endings, credits |
| `viewer.py` | any event string (message or choice menu) in the game's own box; `python -X utf8 tools/debug/viewer.py work/qa/v 000_boss.rls:00e44` |

## How the warp works (verified: regen.py)
- Script VM thread table: `*(0x088E4FF4) + 0x305A8`, 0x64 bytes per thread; +0 flags, +4 PC (a RAM address).
  Script load addresses: array at 0x089BD998; slot 0 is the running script.
- Writing thread 0's PC while a message is open makes the VM continue there once the message is dismissed. On the
  idle world map the thread does not run, so scenes first open a location message.
- Code can be injected: instructions written over the loaded script (offset 0x100, map object setup already run)
  run like any other. A block ends `04 05 <own offset>` (yield loop). Flags can be set with op 19.
- `004_world_map.rls` offsets 0x8240, 0xADF8, 0xDE30, 0x111A0 start the four chapter endings: the first three
  open the next region (Desert, Snow, Chaos), the last rolls the credits.
- Text copy of thread 0's message: UTF-16 at 0x089BB998.

## Emulator facts
- After `game.state.load`, button presses are ignored by the game: boot cold (about 6 s to a loaded save).
- Circle confirms; presses shorter than about 20 frames are often dropped.
- The message box draws half-width ASCII with proportional advance (seen with an injected English line, which
  wrapped mid-word: explicit breaks are needed).

## Not reached
- Dungeons (`001_dungeon.rls` screens): map nodes stay locked until story flags that were not identified. Their
  strings show in the viewer; combat and menus are the same as the field's. Find the unlock before phase 8.
- Boss battles (same battle UI; the boss lines show in the viewer).
- Table and EBOOT strings (menus, items, loading tips) are not in the viewer: they appear on the menu scenes only.
  Phase 5 needs its own way to force them (long names into the tables, or RAM pokes).
- No save editor: the save is written through sceUtility and its layout was not mapped. Stress cases (full item
  lists, max numbers, long names) need RAM pokes through `drive.py` in phase 8.
