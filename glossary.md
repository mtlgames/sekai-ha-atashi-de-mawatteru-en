# Glossary - Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Names of monsters, items, gear, spells, attacks, dishes, quests, places and Pouts are in `tbl/names.tsv`
(JP, tab, EN); they bind in the same way and `batches.py check` enforces both.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Official English title and names: the DS original was released in English as "My World, My Way" (Atlus, 2009). Its
  names win over the Japanese ones (アンジェラ is Elise).
- Honorifics: kept, hyphenated (Name-san), only after a name or a word Elise uses as one (Warcat-chan, hero-chan). Name order: Western (Moe Kagurazaki).
- Romanisation source: official English names, else an earlier fan patch, else Hepburn without macrons.
- Credits: English.
- Register / flavour: breezy modern American comedy. No translator notes, no Japanese words left except -san.
- Abbreviations: none. HP, MP, PP, EXP and Lv. are the game's own.

## Style rules
- ・・・ and ―――  -> `...` or `--`; ！？ -> `!?`; 『』 -> double quotes; （） thoughts -> parentheses.
- Spoken lines after a `[Name]` tag carry no quote marks. A speech written `アンジェラ「...」` inside narration becomes
  `Elise: "..."`; when it runs over several rows, open the quote in the first row and close it in the last.
- ☆ ★ ♪ are part of the voice: keep them where the Japanese has them, at the end of the sentence.
- Full-width digits become plain digits. ☆ at the start of a system message stays: `☆ You got the Gate Key.`
- わがまま is the game's battle and field power: capital `Pout` for the skill ("Pout: Get lost!"), `Pout Points` or `PP`
  for ＷＰ. As a plain adjective about Elise it is "selfish", "spoiled" or "bratty", whatever reads best.
- Pinky's mimicked parts are Head, Hands, Body and Feet everywhere: menus, result art and Nero's lesson (never arms or
  legs). The weapon slot is "Weapon". The status 毒 is "Poison", ": Poisoned" after a name (never Toxic).
- 村長/町長 both are "mayor". The same actor plays every one of them.
- Voices: docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| アンジェラ | Elise | | the heroine, 15, a noble's daughter | Angela, Angella, Alice |
| ピンク | Pinky | | her mimic slime sidekick | Pink |
| パロ | Paro | | parrot that learns spells and repeats them in capitals | Parro, Polly |
| ネロ | Nero | | the warrior her father hired; 戦士ネロ in captions and credits: Nero the Warrior | Neero |
| アレン | Owen | | dungeon merchant, Kate's husband-to-be | Allen, Alan |
| メイミ | Kate | | cheerful dungeon saleswoman | Meimi, Mami |
| オウル | Owl / Owly | | the Sage Owl | Oul |
| オウルちゃん | Owly-chan | | Elise's pet name for him; he objects to the -chan | |
| パロちゃん | Paro-chan | | | |
| 賢者のオウル | Sage Owl | | | Wise Owl |
| モエ | Moe | | rival from an eastern land; full name Moe Kagurazaki | Moé |
| カグラザキ | Kagurazaki | | | Kagurasaki |
| フリオ | Julio | | boy looking for his friend Ludwig | Furio, Fulio |
| ルードヴィッヒ | Ludwig | | Julio's lost friend: the Sage Owl | Ludvig |
| シャベリ | Scoopie | | girl shovel, talks a lot; Scoop's daughter | Shovelly, Shaberi |
| シャベル | Scoop / shovel | | the father's name is Scoop; the tool is a shovel | Shabel |
| 冒険者 | adventurer | | | |
| 冒険者さん | adventurer | | a common noun, so no -san | |
| 冒険者様 | adventurer | | a common noun, so no -sama | |
| アップルタウンの北の村 | village north of Apple Town | | the mushroom village, not North Town | |
| 北の村で失われた迷宮 | village to the north | | the same village | |
| 北の村に行って | village to the north | | the same village | |
| カオスロード | Chaos Lord | | | |
| 失われた迷宮 | lost dungeon | | | |
| 聖水 | holy water | | | |
| 解呪の数珠 | curse-breaking prayer beads | | | |
| 開門の呪文書 | Gate-Opening Spell Scroll | | | |
| 勇者 | hero | | also of Elise; "heroine" only for ヒロイン | |
| 勇者様 | hero | | a title on its own, so no -sama | |
| ドロボウスイッチ | Burglar Switch | | | |
| 警備システム | Security System | | | |
| 天下統一 | Unify the Realm | | written on the Shogun's War Fan | |
| 盗賊の隠れ家 | Thieves' Hideout | | | |
| 四つの難題 | four great trials | | | |
| 神様 | gods | | "the gods", always plural: they exist to indulge Elise | God |
| 最強最悪の | strongest, baddest | | Elise's stock phrase, always in this order | |
| ヒロイン | heroine | | | |
| お父様 | father / Father / Daddy | | Elise says "Daddy" to people she wheedles, "Father" otherwise | |
| 姫さま / 姫様 | princess / Princess | | Nero and the Owl calling Elise | |
| お嬢様 | my lady / young lady / milady | | the handsome adventurer calling Elise | |
| 光のあたし | Light Me / light me | | choice: the good side | |
| 闇のあたし | Dark Me / dark me | | choice: the bad side | |
| 闇アンジェラ | Dark Elise | | | |
| 光アンジェラ | Light Elise | | | |
| コンドル | Condor | | the spies Blue Condor and Red Condor; Nero calls them vultures (ハゲタカ) | |
| ハゲタカ | vulture | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ノーブル・キャピタル / ノーブルキャピタル | Noble Capital | | | |
| グラスランド | Grass Land | | the four lands (州) | Grassland |
| デザートランド | Desert Land | | | |
| スノーランド | Snow Land | | | |
| カオスランド | Chaos Land | | | |
| ホーンテッド村 / ホーンテッドの村 | Haunted | | a village's name; 幽霊屋敷 is the Haunted Mansion | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ＷＰ | PP / Pout Point | | official | WP |
| わがままポイント | Pout Point | | | |
| 経験値 | EXP / experience | | | XP |
| 門のカギ | Gate Key / key to the gate | | | |
| 商人手形 | Merchant's License | | it carries the spell that opens the merchants' gate | |
| ダンジョンメーカー | Dungeon Maker | | | |
| 迷宮 | dungeon / labyrinth / maze | | | |
| 門番 | gatekeeper / gate boss / Gate Boss / guard | | the monster Nero puts at a gate | |
| 魔弾 | Missile | | | |
| 紋章 | crest / Crest | | the fakes end in ’ on screen: `Evil Crest’` | |
| 勾玉 | magatama / Magatama | | | |
| 道具屋 | Item Shop / item shop | | | |
| 武具屋 / 武器屋 | Arms Shop / arms shop / arms dealer | | the person is the arms dealer | |
| 宿屋 | inn / Inn | | | |
| 広場 | plaza / Plaza | | | |
| クエスト | quest / Quest | | | |
| モンスター図鑑 | Bestiary | | | |
| アイテム図鑑 | Item Catalog | | | |
| 本日のディナー | Today's Dinner | | | |
| 結界 | barrier | | 風の結界 is the wind barrier | |
| 水晶玉 | crystal ball | | | |
| 修行場 | training grounds / training ground | | | |
| 呪文書 | spell scroll | | | |
| 光の魔法 | holy magic / Holy magic | | | |
| ギルバート貨 | Gilbert Coin / Gilbert coin | | | |
| ギルバート | Gilbert / gilbert | | the currency, shown as G | |

## Decisions from earlier batches
- The letter-shaped floor that spells ANGELA (s001_14654 to s001_1496C): the map can't change, so Angela is Elise's
  middle name, only there: "Carve your middle name, Angela!" and "So you've carved your middle name!"
