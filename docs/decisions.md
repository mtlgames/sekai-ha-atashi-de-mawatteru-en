# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 are the owner's standing answers for unattended runs.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. The run ends at a built and verified release zip; never publish or change the repo's visibility. |
| D7 | 2026-12-28 | Review agent for independent reviews | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py`. |
| D8 | 2026-12-28 | Existing saves or savestates | - | None provided; build the debug tool. |

D9-D15 were made by the agent under D6 (nobody to ask during the run); the owner can overrule any of them.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D9 | 2026-12-28 | Names and title | DS localisation (Atlus, "My World, My Way"), Hepburn | The DS names, by D2: the PSP game is a remake of it. アンジェラ is Elise, ＷＰ is PP, and so on; sources are guides and reviews of the DS game, so a few names may be off. The English title is "My World, My Way", subtitle "Princess of Light and Dark" (our own: the PSP version had no English release). |
| D10 | 2026-12-28 | Title logo | redraw, keep | Kept Japanese by D5: the logo of this version has no official English one. The first frame of ED.PMF, ICON0 and the save icons show the same logo. |
| D11 | 2026-12-28 | Fixed 9-character name fields | abbreviate, engine work | Engine work by D4: string tokens and word wrap (`docs/re/tokens.md`). Names too wide for a window are drawn in condensed letters, not shortened. |
| D12 | 2026-12-28 | Speaker names in dialogue | keep the quote marks, colour the name | Name in orange, speech without quote marks: two more characters per line and easier to read. |
| D13 | 2026-12-28 | The dungeon floor shaped like the letters ANGELA | change the map, explain it | Angela is Elise's middle name in that one puzzle. Changing the map is a bigger risk than one line. |
| D14 | 2026-12-28 | Names without an official English form | - | Scoop and Scoopie (シャベル, シャベリ: shovel, and the chatter in しゃべり), Julio, Ludwig, Moe Kagurazaki, Fugue Vixen, Dark Elise. |
| D15 | 2026-12-28 | Staff names in the credits | Hepburn, leave out | Most common Hepburn reading; no published reading was found, so all of them are unverified (`gfx/credits.tsv`). |
| D16 | 2026-12-28 | When to stop polishing | repeat until a re-read has no Minor, cap the rounds | Made by the agent under D6: three fix rounds, then the fourth re-read's Minor notes were waived (`docs/polish.md`). Each re-read returns new preference notes; no Critical or Important finding was open. |
| D17 | 2026-12-29 | First local package | 1.0 or a prerelease | 1.0 under D6. The package stays local. Keep the 16 MiB audit limit by reusing the disc's compressed dungeon models. |
| D18 | 2026-12-29 | Visible limitations | redraw further or document | Under D6, retain the small movie cleanup artifacts, the original portrait layout and separate ++ in some Bestiary entries. The text is readable, and reworking these would require more video editing and changes to shared windows. Both READMEs list these along with D10, D11, D15 and testing limits. |
| D19 | 2026-12-29 | Arms shop aside in s003_07F50 | add a forced break or keep automatic paging | Under D6, keep the automatic break for v1.0. The last word continues on a new page, with a clear prompt and no split word or clipping. A forced break would leave the previous page partly empty. See `docs/bugs.md`. |
| D20 | 2026-12-29 | Publish v1.0 | - | The user asked to publish, then clean up. This lifts D6's no-publish rule and D17's "stays local" for v1.0: public repo and GitHub release, as in the sibling repos. Later versions still need the user's word. |
