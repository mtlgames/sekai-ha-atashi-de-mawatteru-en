# Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess (PSP, ULJM05468) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder, `python tools/skill.py <script.py> args` runs one of its scripts. Read its SKILL.md before ROM, text or QA work. Never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/sekai-atashi_en.iso (checks the dump against `rom.sha1` first)
- Markers:  `python -X utf8 tools/build.py --marker` then `docs/re/markers.md` for cold-boot shots and the width gate.
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/sekai-atashi_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Scenes:   `python -X utf8 tools/debug/regen.py` (debug tool: every scene from a cold boot; `docs/re/debug.md`); any string: `tools/debug/viewer.py`
- Release:  `python -X utf8 tools/release.py --version X.Y` (add `--force` to rebuild the same local version, never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`; `python -X utf8 tools/skill.py fetch_emu.py ppsspp-headless` (also `ppsspp`, `xdelta3`); `pip install pytest pillow numpy capstone keystone-engine pyeboot`

## Paths
- Original ROM: `rom/Sekai ha Atashi de Mawatteru.iso` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked: `work/iso/` (`python tools/iso9660.py x <iso> work/iso`).
- Emulator: PPSSPPHeadless QA fork qa-4, shared install in `%LOCALAPPDATA%\translate-retro-game\ppsspp-headless\`; GUI PPSSPP 2.0.2 in `tools/ppsspp/` (gitignored). Hardware-like settings: `tools/emu-config/ppsspp-hw.ini`. No Lua on PSP: drive RAM through `psp.py`. Savestates: `work/states/`.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch `translate-retro-game:<type>` (translator, reviewer, visual-qa, playtester, graphics; Codex: `.codex/agents/`, opencode: `.opencode/agents/`), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Never ship a decrypted EBOOT: re-sign it (`references/platform-psp.md`) and QA the signed file.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
