# Release playtests and bugs

Candidate v1.0, SHA-1 `fe7625c1a9d06311355fdb55607d0df84027bb43`. The playtest copy
`build/rc2.iso` and the regular build were compared byte for byte. Each session's route and report are in
`work/qa/playtest/final-<land>/` (not in git). Its states and screenshots, and the pictures named below, were deleted
in the clean after the release: replay the route in `log.tsv` to get them back.

| Chapter | Session | Coverage |
|---|---|---|
| 1 | grass | Through step 0028. Loaded a field save, checked both quest pages and every main menu entry, entered town, spoke to the mayor, bought and equipped the Hunter's Bow. |
| 2 | desert | Through step 0023. Played the return to Noble Capital and the party after the Queen Elf, then reached Starting Town on the Snow Land map. |
| 3 | snow | Through step 0015. From the return to Noble Capital after the Fugue Vixen to Starting Town on the Chaos Land map. |
| 4 | chaos | Through step 0015. Played the final meeting with the adventurer, Nero's congratulations and the closing narration through to the scrolling English credits. |

## Dungeon load

- [x] Fixed in v1.0. The first compressed candidate stopped during dungeon entry in both `dungeon` and `floors`. PPSSPP reproduced the failure while loading ROOM_MDL.BIN.GZ. Replacing the empty stored blocks at the joins with one-byte blocks fixed both routes. See `docs/re/containers.md`.

## 2026-12-29 playtest - rc2.iso sha1 fe7625c1a9d0
Evidence: `work/playtest/final-grass-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0021-0022 - waived under D19. On the first visit to the Grass Town arms shop, Elise's aside in `s003_07F50` ends with “you...?)” on the next page. The original fits in two Japanese lines (`work/qa/shop-original/f005950.png`). The four English lines use two pages. Both parts are readable, with the normal continuation arrow and no missing text.
