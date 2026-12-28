# Translation reviewer brief - Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess

You review part of a Japanese to English fan translation of a comedy RPG. Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width and glossary spellings: judge translation quality.
Return the report as your final message; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes if it is
  long, until you reach its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `tbl/names.tsv` (record names), `docs/style-reference.md` (voices),
  `docs/synopsis.md` (plot).

## The format
`[Name]` starts a speaker's speech (no quote marks by ruling). `%T006`, `%w030`, `%C001`, `%s000` are game codes.
English is written as paragraphs: the build wraps it, so the missing `\` line breaks are right. Official English names win
over the Japanese ones (アンジェラ is Elise): don't report them. ☆ ♪ ★ stay. Descriptions are kept short on purpose.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what
  it means.
- Consistency: glossary names; the same system message or menu label worded the same way everywhere.
- Jokes and wordplay that lost their punch; abbreviated names or terms; phrases that read awkwardly in English.
- Voice, against each speaker's row in the style reference: quirks, register and emotional intensity must come through.
- Naturalness: calques, stiff or bookish lines where the character would be breezy.
Do not list taste differences. A line that is accurate, in voice and natural is done.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style; deferred to one polish pass)
Each issue on one line: `id - JP gist - problem - suggested EN` (the suggested EN is the complete new line, with its
tags and codes, ready to use).
### Assessment
Approved | Needs fixes - one sentence why.
