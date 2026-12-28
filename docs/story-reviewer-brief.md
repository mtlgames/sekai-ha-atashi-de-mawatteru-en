# Story reviewer brief - Sekai wa Atashi de Mawatteru: Hikari to Yami no Princess

You read one chapter of a Japanese to English fan translation straight through, the way a player meets it, judging what
per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents. Return the report as
your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line in script order, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes, until
  its last line, `## END - N entries`; state N. Script order is not always play order: choices stand before their
  question, and alternative answers follow each other (they are not one conversation).
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voices), `glossary.md` (rulings).

Format: `[Name]` starts a speech, without quote marks by ruling. `%T006`, `%w030`, `%C001`, `%s000` are game codes. The build
wraps the text, so missing `\` breaks are right. アンジェラ is Elise by ruling.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line
  where a voice drifts or goes neutral.
- Emotion: comedy, anger and the few touching beats are as strong as the Japanese; a running gag keeps its punchline.
- Consistency: the same system message, quest or Pout worded the same way.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `id - JP gist - problem - suggested EN` (the complete new line, with its tags and codes).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
