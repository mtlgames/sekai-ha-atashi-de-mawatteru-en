# My World, My Way — Princess of Light and Dark

English fan translation of *Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess* (世界はあたしでまわってる 光と闇のプリンセス) for PSP.

This repository contains the translation and build tools. Download the patch from [Releases](https://github.com/mtlgames/sekai-ha-atashi-de-mawatteru-en/releases/latest), or [build from source](#build-from-source).

## Apply the v1.0 patch

Use your own unmodified Japanese UMD dump of *Sekai wa Atashi de Mawatteru - Hikari to Yami no Princess* (PSP, ULJM-05468). [Look up the disc by SHA-1 on Redump](http://redump.org/discs/quicksearch/53403a4bb90f6f1f78ad56f4c6066b7ad04f6ea4/).

| Original ISO | Value |
|---|---|
| Size | 311,001,088 bytes |
| CRC32 | `3B763904` |
| MD5 | `5516da8ace2107f0d4bdd64f7fcb5675` |
| SHA-1 | `53403a4bb90f6f1f78ad56f4c6066b7ad04f6ea4` |

1. Check the original ISO against the table above. Extract the ZIP and put the patch in the same directory as the ISO.
2. With xdelta3 on your PATH, run the command below. Change the input filename if needed.

```sh
xdelta3 -d -B 311001088 -s "Sekai ha Atashi de Mawatteru.iso" My_World_My_Way_PSP_EN_v1.0.xdelta sekai-atashi_en.iso
```

3. Start `sekai-atashi_en.iso` from a cold boot. An emulator state from another build can load its old text and code. Back up your saves before playing.
4. Choose **New Game** with Circle. Cross cancels and Triangle opens the menu on the map.

The v1.0 patched ISO is 320,663,552 bytes with CRC32 `7F53DF28` and SHA-1 `fe7625c1a9d06311355fdb55607d0df84027bb43`.

## Translation status

| Part | What to expect |
|---|---|
| Story and dialogue | All four chapters in English, including choices and battle dialogue. |
| Menus and system text | English items, skills, quests, tutorials, save text and PSP menu title. The console controls its own dialogs. |
| Graphics | English menus, signs, chapter cards and loading tips. The original Japanese title logo remains on the title screen, icons and opening frame of the ending movie. |
| Name entry | The game never opens this screen. Its text and tabs were translated in the files only. |
| Songs and credits | English credits, including the ending movie. Audio and vocals are unchanged. |

## Known issues and testing

- The ending movie has faint traces of the original lettering in a few frames. Some staff names have more than one possible reading.
- Some long names use narrow letters. A gear upgrade mark (`++`) can wrap to a separate line in the Bestiary. A few headers overlap portrait art, as in the Japanese game.
- On the first visit to the Grass Town arms shop, the last word of Elise's aside appears on the next page.
- Small background markings are decorative. The emblem on the Vixen's model is hard to make out even after translation.
- Testing used PPSSPPHeadless qa-4. The tour covers scripted scenes, menus, stress cases and the credits. Chapter playtests sampled the story. There was no continuous start-to-finish playthrough or hardware test.
- The PSP home menu, some save errors, boss fights and the locked chest prompt with its price were not verified in normal play.

## Credits

Global A Entertainment made the original game. The English names follow Atlus's Nintendo DS localization of *My World, My Way* where known. *Princess of Light and Dark* is this project's English subtitle.

The mtlgames translation project used AI assistance for translation, programming, editing and testing, including Codex reviews. Graphics use lettering from Kaushan Script, Lilita One, PT Sans Narrow and Silkscreen.

This is an unofficial fan project with no affiliation to the rights holders. Share the patch only. Do not distribute pre-patched ISOs.

[Report a problem](https://github.com/mtlgames/sekai-ha-atashi-de-mawatteru-en/issues/new/choose) with the patch version, location, what happened and a screenshot or save if possible.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build from source

Install Python 3.12+ and FFmpeg with libx264 on your PATH. The first build caches the translated ending movie and uses about 2 GB of scratch space for the video alone.

```sh
git clone https://github.com/mtlgames/sekai-ha-atashi-de-mawatteru-en
cd sekai-ha-atashi-de-mawatteru-en
python -m pip install pytest pillow numpy capstone keystone-engine pyeboot
# copy your dump to: rom/Sekai ha Atashi de Mawatteru.iso
#   (311001088 bytes, SHA-1 53403a4bb90f6f1f78ad56f4c6066b7ad04f6ea4; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/sekai-atashi_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Global A Entertainment's and is included
only so the translation can be checked against it. Sekai wa Atashi de Mawatteru is (c) 2009 Global A Entertainment; this
project is not affiliated with them. Do not share patched ROMs.
