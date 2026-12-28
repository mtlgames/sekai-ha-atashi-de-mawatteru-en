# Visual-QA reviewer brief - Sekai wa Atashi de Mawatteru (PSP)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## Judge
Sheets are contact sheets: several shots of the game side by side, each 480x272 or a crop of its message box. Read
each sheet whole first, then every line letter by letter. If a line can't be read, answer `issue` "unreadable at
sheet scale", never a guess.

An `issue` is any of:
- Japanese still visible (the exceptions are listed below);
- text overflowing a box, clipped by a frame, running into another text or number, or running off screen;
- text off-centre where the original centres it: an option in its selection box, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split over two lines, a line broken long before the box is full with no reason;
- an empty box where text belongs;
- a cursor or icon covering a letter; two choices joined on one line; a page whose first row is blank; text left over
  from the previous entry or screen;
- a list whose entries open a detail view with no opened entry on any sheet of that scene;
- a name that differs from the glossary;
- a sentence that is not English a player would accept: a missing space, a doubled word, a wrong number form.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`. Name the tile and quote the text.

Standing non-bugs, `ok`:
- a last line of one word where the line above is full (the game wraps by width);
- in dialogue crops: the third line of a message sits on the lower border of the box, as in the original; the crop
  cuts the picture above the box; the text starts right of the speaker's name, wherever that name ends;
- a page that ends in the middle of a sentence when the next tile (`_p2`, `_p3`) goes on with it;
- in dialogue crops: yellow text (dungeon messages) and white text without a speaker over the picture or across the
  upper border of the box. The tour shows every message in one place; in the game that style has no box behind it;
- text still typing out (a line that stops in the middle of a word or sentence, with later tiles showing the rest);
  a box or screen mid-fade, mid-slide or mid-zoom; a cursor caught mid-blink;
- a black or half-drawn scene while the game loads;
- the title logo and the save icon stay Japanese (owner's ruling D10); no English logo exists;
- the PSP's own save and load dialogs (black screen, "Save", "Do you want to overwrite the data?") belong to the
  console, not to the game;
- the lettering is a hand-written style with wide spacing; names and long labels may use a narrower cut of the same
  letters, also beside the normal one in a list;
- digits are full width and set apart from the word before them, as in the original;
- decorative scribbles painted on signs, barrels and scrolls;
- the tour sets stats, money and items by hand: odd amounts, 0 HP or a full bag are not bugs. It also shows some
  message boxes with a message swapped in, so the buttons (Yes/No) under it may not fit the sentence;
- in dungeon narration (yellow or white lines without a speaker), empty rows above the text: the original fills that
  box from the bottom;
- unused records, which the tour shows because the tables hold them, translated as they stand: names and descriptions
  "0", "None", "Not Set", "Undecided", "Weapon 80", "Moved to Food 1", "Reserved Battle Item", rows of A, B and C, an
  unnamed place, a list row or price without a name, an empty description of Warp;
- swapped-in messages: scenes `field_messages`, `dungeon`, `shop_lines`, `mimic` and `pouts` read many messages in the
  place of one, so a sentence may be half of a pair, break in the middle of a word, show a yen sign for a line break,
  repeat on two lines or name another body part than its picture. Each is seen in its own box in another scene
  (`field_pout*`, `floors`, `inn_hungry`, `inn_night`, `battle_*`);
- scrolling credits cut at the edge of a tile: the next tile starts at once beside it, so two names seem to run together;
- "MAG" on the battle icon (the original's own English lettering), "Mister" and "Arms Shop Mister" (what Elise calls him),
  "Training Hall" (a room, not the training grounds), "the haunted house" (Elise's words for the mansion);
- a quote or bracket that opens on the tile before (`_p1`) and closes on this one; a sentence that stops at the end of
  a sheet's last tile (the next sheet goes on with it);
- a header that starts over the edge of Elise's portrait ("Elise's Gear", "I hate this area!"), and the cursor's tip
  touching "Weapon": the original's layout, and the text is on top;
- compared with the original's own shots, where they are the same: "Description: Item 35" and "Item 36" (two unused
  items); the empty panes beside the repeated "Bat Drumstick" in `menu_items_kept`; the last two rows left over on the
  last page of `pouts`; "Pearl of Thirst" and "Restores one ally's HP" in `quest_items`;
- a "++" that wraps to the next line without its item ("Cat Dress / ++") in the bestiary's equipment lists;
- `tips`: the loading bubble held over the field, so its portrait stands on the field's button help;
- a battle window without its text in the one frame after it opens (`battle_status`, `battle_starts`);
- `Crest’` with the mark: the fake crests; the mark is the joke;
- "A scoop named Scoop" (a joke), "Left" for a count still needed, and "Hm..." beside Elise on the page of a find;
- a quest giver's name printed across the portrait, and HP/MP/PP labels over a portrait: the original's layout;
- two screens in one tile's fade: a list closing while a menu opens;
- anything identical in the original's sheet.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
