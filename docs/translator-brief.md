# Translator brief - Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess (PSP, 2009)

You translate part of the Japanese script into English for a fan patch. It is a comedy RPG about Elise, a spoiled rich
girl who goes adventuring to win a boy and gets her way by pouting at the world.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Write your own translation from the Japanese.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut. Bash `sed -n`
works too. Run Python as `python -X utf8`.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match these voices.
2. `glossary.md` - rulings and style rules at the top. `build/terms_<batch>.txt` has the binding terms of your batch.
3. `docs/synopsis.md` - plot, who is who and the late reveals. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>(empty)<TAB>form<TAB>limit<TAB>Japanese`. Rows are in script order: use neighbours for context.
- form `dialogue`: event text. `[Name]` starts that speaker's speech; one row can hold several speakers. A row without
  a tag continues the last speaker, or is narration, a sign or a system message. A speech often runs on over several
  rows: make them read in sequence.
- form `choice`: a menu option the player picks; it comes just before the text of the question it belongs to.
- other forms: menu labels, help lines, descriptions. The limit gives pixels and lines (about 10 px a character).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc, not a script)
`id<TAB>English`, every input id once, same order. ASCII plus ☆ ★ ♪ and the other symbols the Japanese has
(× ○ △ □ ◎ ● ■ ※ ← ↑ → ↓ ’ ①②③).

## Format
- **Write paragraphs. Never lay lines out by hand:** the build wraps them. The Japanese `\` and full-width spaces only
  lay out the original; drop them. Use `\` in English only where a new line is part of the meaning: signs, lists, a
  system message in the same row as speech. Drawn frames of □ stay, redrawn around the English and centred.
- `[Name]` tags: copy them exactly, same tags, same order, then one space and the speech without quote marks.
- `%T006` (typing speed), `%w030` (pause), `%C001` (colour), `%s000` (a name the game inserts) are codes: keep each one,
  the same number of times, at the matching spot in the sentence. `%s000` in a `[ ]` tag or in text is a name.
- `{lf}` is a line break in menus: keep it where the English needs two lines. Never write a bare `%`: write "percent".
- An empty tag `[]` in the input is a speaker with a blank name; keep it.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id ID`. Never edit anything but your .out.tsv files.
If the check rejects a line that is right (a term used in another sense), reword so it passes; if that would make the
line wrong, report it as `CHECK: id - why`.

## Style
- Keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so
  the joke lands (no translator notes). Fourth-wall jokes stay fourth-wall jokes.
- Keep the speaker audible, with the devices in the style reference. A line any speaker could have said is a mistake.
- English runs about as long as the Japanese: battle talk (s000) must fit the pages the original had.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the
  meaning and report `LONG: id`.
- Singular "they" for monsters and people whose sex is unknown; no a/an or suffix glued to `%s000`.
- Flirting and vanity stay at the original's all-ages level.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`,
`CHECK: id - note`.
