# Graphics text survey

Method (**verified** by looking at every sheet): `gim.py scan work/unpacked` (4058 GIMs, 1122 unique),
`tools/gimsheets.py` contact sheets, DXT5 town backgrounds decoded separately, `ffmpeg` frames of both movies,
the disc PNGs and CARD.BIN's two PNGs. IDs are `work/gim/<ID>.gim`; `index.tsv` there lists every copy, and the
build must write all copies. The phase-5 marker tour confirmed the title art, dinner header, shop sign
and save icon remain independent of the text. Existing saves also retain the old player and metadata strings.

## Japanese to redraw (D5)
| Where | ID | Text |
|---|---|---|
| battle/result UI atlas | 103_0 | レベルアップ, モノマネ獲得, 新しい頭/腕/体/足, 獲得魔法, 今の頭/腕/体/足, element icons 光 炎 氷 他 (他 is "other", on the green one), one-kanji status icons (毒 酔 睡 凍 封 反 沈 パ 強 ...) |
| skill-learned banner | 112_0 | パロが敵の呪文を聞き覚えました |
| dinner screen | 220_0 | 本日のディナー |
| town signboards | 221_0 | 武器屋, 道具屋, 宿屋, 広場, 怪しい家 |
| dungeon emote | 1146_0 | ふむ |
| speech emote | 097_6F4 | ま |
| effect emblem | 483_35D78 | 九 |
| name entry tabs | 1765_0 | ひらがな, カタカナ |
| ending credits stills | 1445_0-1450_0, 1452_0-1468_0 | staff roles and names (D3: English) |
| ending movie | MOVIE/ED.PMF | burned-in staff and cast credits, last line 今夜、あんたの夢にでるわよ☆ (D3: English; needs a video re-encode) |
| XMB description | PSP_GAME/PIC0.PNG | title and 5 lines of blurb |

All rows are redrawn (phase 6): `tools/gfx_ui.py`, `tools/gfx_credits.py` and `tools/gfx_movie.py`, with the texts in
`gfx/`. `tools/gfx.py` finds each image by md5 in every disc file, so all copies change; `gfx.py check` fails on a pixel
changed outside the declared rects, `gfx.py preview <group>` writes before and after PNGs to `work/gfx/out/`.

## Seen in the game (phase 8, scenes of `tools/debug/tour.py`)
| Picture | Scene |
|---|---|
| 103_0 battle atlas | mimic, mimic_again, battle_end |
| 112_0 spell banner | paro_learns (`win*`) |
| 220_0 dinner | inn_night, food |
| 221_0 signboards | arms_shop, item_shop, plaza, village_inn (the shady house's sign is never used) |
| 1146_0 Hm... | gather (beside Elise on the page of a find) |
| 097_6F4 Ma, crossed out | hush (`bubble*`: magic sealed) |
| 483_35D78 emblem | vixen: the model was filmed, the sign itself is not legible from any side |
| credits, ED.PMF | ending4 |
| 1765_0 name entry tabs, ENDING.BIN stills | never loaded: seen in the file only |

## Kept Japanese (D5: logo with no official English version)
- Title logo: GIM 2626_0, PSP_GAME/ICON0.PNG, CARD.BIN PNGs (memory-stick icons), first frame of ED.PMF.

## No translation needed
- English/digits only: 108_0 (digits), 242_0, 1564_0, 093_A60, 1451_0, 1633-1639 (CHANGE/UP/DOWN), 2628_0, 2668_0.
- Decorative scribbles painted into backgrounds and models (shop tags and posters 136_0/137_0, scrolls, signs,
  barrels, gravestones): not legible text.
- MOVIE/OP.PMF, town backgrounds (only "INN"), world map, PIC1.PNG: no Japanese.
