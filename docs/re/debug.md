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
- Early state-load tests missed input. On PPSSPPHeadless qa-4, `play.py` with 20-frame presses works
  from states on the same build. Cold-boot the tour and make new states after each rebuild.
- Circle confirms; presses shorter than about 20 frames are often dropped.
- The message box draws half-width ASCII with proportional advance (seen with an injected English line, which
  wrapped mid-word: explicit breaks are needed).

## RAM (offsets from VM = `*(0x088E4FF4)`; verified in the game, phase 8)
| Offset | Content |
|---|---|
| 0x2E200 | bag: {s16 id, s16 -1}; items (r006) 0+, weapons (r033) 1000+, gear (r005) 2000+, ingredients (r035) 4000+ |
| 0x2E426 / 0x2E428 | PP maximum / now, s16 (script op 3B adds to the maximum) |
| 0x2E45C | field cells, one byte: place * 0x60 + row * 12 + column (op 50 writes one). 1-4 gates, 5+ = table r012, **0x32 and up = dungeon entrances** |
| 0x3000C | characters, 0x7C each: name, +0x10 present (1), +0x1C spells (u32 mask), +0x24 level, +0x26 HP, +0x28 max, +0x2A MP, +0x2C max, +0x2E strength, speed, toughness, wisdom |
| 0x30180 | money, u32 |
| 0x30188 | personal quests, s16 each (op 2C): 2 = giver and text shown, 4 = done |
| 0x301B0 / 0x301CC | accepted town quests: 7 x {s16 id, s16 left} / count (op 3D adds one) |
| 0x303A2 | known field Pouts, bits (op 3C) |
| 0x303A6 | story flags, one signed byte each (ops 18-1B); flags 20-24 are the chapter steps |
| 0x306AC | known Pouts, bits (op 4A) |
| 0x306D8 | monsters seen, 19 bytes of bits |
| 0x30724 | message banks: a pointer per bank to its string pointers |

| 0x2FD5C | finds: what lies on each cell, u16, 8 a row; 3000 + n = find n of a quest (r025) |
| 0x2FFC2 | place, one byte |
| 0x306AB | 1 = dark Elise (Pouts 38-43 are hers only) |
| 0x306B4 | spells Paro has heard, bits |

Other structs: battle `*(0x088E936C)` (+0 step, +0x1C state, jump table 0x088A46DC, +0xA48 Pout Frenzy); field
`*(0x088EB38C)` (+0x3C column and row, +0x84 quest records). A battle starts at 0x0886FD04 with $s1 = pack and $s0 =
monster: patch the two instructions there to meet any monster (scene vixen).

**Dungeon:** in the field save write 0x32 to place 0's cells and press circle ("Enter the dungeon?"). The game reads the
cell under the player at that moment, so any cell type can be tried in place.
**Events:** an injected instruction must end with `3A 0`, `04`, or the event never closes (`tour_scenes.inject`).

**Shops:** `45 <goods>`, `2E <kind>` injected from an open shop opens any other kind (scenes plaza, village_inn).

## QA tour (phase 8)
`python -X utf8 tools/debug/tour.py [--jobs 4] [SCENE ...]` runs the scenes of `tour_scenes.py`; each leaves shots, every
string drawn with its position (`text.tsv`) and texts that run into each other (`overlap.tsv`) in `work/qa/tour/`.
Then `overlap.py`, the skill's `textcover.py`, `unseen_calls.py`, `sheets.py`. `probe` is for finding routes.
PPSSPP memory breakpoints (`tour_scenes.readers`) tell which code reads a picture: that is how the page of a find was
found, after no scene had shown the picture 1146_0.

## Chapter playtests

Start chapter 1 with `python -X utf8 tools/skill.py play.py work/playtest/grass --rom build/sekai-atashi_en.iso --wait 900`.
With the English world save from regen.py, `python -X utf8 tools/debug/playstarts.py` boots the image anew for
each later chapter and warps to its finale. For example, start chapter 2 with
`python -X utf8 tools/skill.py play.py work/playtest/desert --rom build/sekai-atashi_en.iso --state work/playtest/starts/desert/start.ppst --wait 190`.
Use snow and chaos for chapters 3 and 4. Use fresh session folders and follow `docs/playtester-brief.md`.

## Not reached
- Boss battles (same battle UI; the boss lines show in the viewer).
- An empty bag opened from the menu by RAM pokes crashes the original game too (same address): not ours.
- The dungeon question for a chest without a key (m039_001) with its price beside the second line: the text ends at
  x222, the price starts at x280.
- No save editor: the save is written through sceUtility and its layout was not mapped. Stress cases are RAM pokes in
  the tour's scenes (stress, bag*, menu_*).
