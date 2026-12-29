# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release 1.0 published on GitHub on 2026-12-29 (D20). `python -X utf8 tools/build.py` writes the English ISO, with a
  signed EBOOT, all graphics and the ending movie.
- **Done:** phase 0 (setup), phase 1 (recon: `docs/re/`, check `python -X utf8 tools/recon_check.py`). Script format
  fully parsed and rebuildable (`tools/rls.py`, 3726 strings); tables (`tools/dtbl.py`); font (`tools/fontbin.py`,
  proportional, has ASCII); graphics survey (`docs/re/graphics.md`).
- **Done (phase 2):** debug tool, `docs/re/debug.md`. `python -X utf8 tools/debug/regen.py` (~12 min) reaches 34
  scenes from cold boots, all four chapters and the credits included; `tools/debug/viewer.py` shows any event
  string in the game's box. Gaps: dungeons and boss battles not reached, table strings not in the viewer, no save
  editor (details in debug.md).
- **Done (phase 3):** `python -X utf8 -m pytest -q tests/test_identity.py` rebuilds 492 files directly from the
  dump, checks 2675 leaf paths and compares the entire ISO byte for byte. See `docs/re/containers.md`.
- **Done (phase 4):** `python -X utf8 -m pytest -q tests/test_extract.py`. 6,979 text rows plus 419 data rows in
  `script/`, 15,285 physical slots including duplicates. See `docs/re/extraction.md`. The test wants only extracted
  files in `script/`, so the name and speaker lists are in `tbl/`.
- **Done (phase 5):** `python -X utf8 tools/marker_check.py`, with the limits in `docs/boxes.tsv`. It reads the default
  output ISO: it passes only after `build.py --marker` and fresh marker shots, not on the English build.
- **Done (phase 6):** `python -X utf8 tools/phase6_check.py`.
  - Script: 6,979 rows in English, 53 batches, each reviewed by codex, every Critical and Important finding fixed. Story
    pass: a full read by codex of the current text of all 13 chapters, no Critical or Important finding left. A chapter
    whose text changes needs a new full read, not a check of the changed lines: `batches.py chapters`, `qa_gate.py init`,
    review, `qa_gate.py verdict ... --polish docs/polish.md`.
  - `batches.py sync` rewrites the batch outputs in `work/tl/` from the script and checks them; the translators' own
    files are in `work/tl/submitted/`.
  - Engine: string tokens, word wrap and two widths of condensed letters (`docs/re/tokens.md`), wrapping and speaker names in
    `tools/english.py`, names in `tbl/names.tsv`, checks in `tools/batches.py lint` (part of `tools/check.py`).
  - Graphics: 31 images, PIC0 and ED.PMF redrawn (`docs/re/graphics.md`). The logo stays Japanese (D10).
  - Cold-boot shots looked at: title, prologue, world map, town prompt, dialogue, field menu and its pages, quest list,
    town map, inn, food, arms shop, battle menu, field; status screen well and poisoned (an icon, no word), gear list.
- **Done (phase 7):** `python -X utf8 tools/phase7_check.py` (tests, text lint, phase 6 check, build,
  `tools/verify_build.py`, polish list closed). verify_build: every byte of the ISO outside the changed files, their
  directory records and the volume size equals the dump; the build's write log (`build/*.writes`, ~170 MB) passes
  `tools/romdiff.py`; members change only in text slots, script strings and jump targets (same instruction), the pool
  and condensed font entries and redrawn images; the EBOOT is the hook patch word for word outside its text slots;
  all 6,956 rows with English are read back from every copy; a scan without the extractor (two Japanese characters in
  a row, both byte phases) finds nothing but the triaged false positives in `tools/jp_known.tsv`.
  `tools/story_review.py` runs the story pass for every chapter without a current verdict.
- **If the scan fails after a text edit:** an EBOOT English string moved under a `jp_known.tsv` line (its bytes read
  as UTF-16 look like kanji). Check the bytes, then move the line.
- **Left from the phase 7 reviews (Minor, not fixed):** the description lint counts wrapped rows but not the width of
  each line (and wraps at 150 px, insertion at 152); 23 non-Japanese source rows have no English and no keep reason;
  the pre-commit check runs tests and lint only. Phase 9 added a check for the built XMB title's length field.
- **Done (phase 8):** `python -X utf8 tools/phase8_check.py`. It reads what the tour left in `work/qa/` (not in git): after
  any change to the build run, in this order, `tools/debug/tour.py --jobs 4` (all scenes, about an hour), `tools/debug/sheets.py`,
  `qa_gate.py init` and `todo`, `vqa.py codex` on the chunks, then the check. An unchanged sheet keeps its verdict.
  - Every script row was drawn by a scene or has a reason in `docs/text_unshown.tsv`; no text runs into another
    (`overlap.py`, exceptions in `docs/overlap_ok.tsv`); centred boxes are in `docs/centred.tsv`.
  - `tools/debug/unseen_calls.py` lists text calls in the code whose position no scene has logged. What it still lists was
    looked at: windows that slide (same text at another x), and the two entries under "Not reached" in `docs/re/debug.md`.
  - Found and fixed in the game: element names and mimicry labels against their values, "can't equip" lines, long skill
    names on the mimicry pages, quest names on the page of a find, the inn's Pout line, a word that left the item pane,
    letter edges that stayed on the item pane, the bag's "you must keep it" box, the gap after the fake crests' mark.
  - Visual review by codex: 503 sheets, every one with an ok, none open.
  - Seen once, not explained: in one tour of an earlier build PPSSPP ended by itself while events02 loaded the save. The
    scene passed when run again, and 40 loads in a row passed. In a later tour scenes stopped with MemoryError because the
    PC was short of memory, which may be the cause of both: run the event scenes with `--jobs 1` or 2 when others work.
  - Pictures: `docs/re/graphics.md` says which scene shows each redrawn one.
- **Done (phase 9):** `python -X utf8 tools/release.py --version 1.0 --force` exited 0 on 2026-12-29.
  `release/My_World_My_Way_PSP_EN_v1.0.zip` holds only the xdelta patch and README. Applying the patch to a
  clean copy reproduced `build/sekai-atashi_en.iso` byte for byte (320,663,552 bytes, CRC32 7F53DF28,
  SHA-1 `fe7625c1a9d06311355fdb55607d0df84027bb43`). The patch audit passed at the original 16 MiB limit.
  - Tested the signed build from a cold boot. All 90 scenes ran on this hash. The two changed sheets
    (`dungeon_00`, `floors_00`) passed two Codex reviews after the compression fix. All 503 sheets and 13 story
    parts passed, with zero stale scenes. 6,889 of 6,956 English rows were logged, 67 exceptions in `docs/text_unshown.tsv`.
  - Chapter playtests on the byte-identical `build/rc2.iso` are in `docs/bugs.md`. One minor page break retained
    (D19). The four page screenshots are from the final smoke and tour.
- **Next:** player reports (`gh issue list --label bug`). Reruns need the QA records in `work/`, which `clean.py` keeps.
  Cleaned on 2026-12-29: `build/`, `work/unpacked/`, the tour frames, `tools/ppsspp/` and `tools/xdelta3/` are gone.
  Before new work run `fetch_emu.py` for `ppsspp` and `xdelta3` (AGENTS.md, Fresh clone),
  `python -X utf8 tools/arc.py x work/unpacked`, then the build (the ending movie is encoded again).
- **Open risks:** never seen on a screen: the two save dialogs for a full or missing Memory Stick, the title in a real
  XMB, the name entry screen (the game never opens it). The Vixen's sign (483_35D78) is not legible in the game.
  Staff name readings are unverified (D15), most doubtful: 二十翔 Sho Hatachi, 平松功光 Isamitsu Hiramatsu, 川上夏季
  Natsuki Kawakami, 窪田雄祐 Yusuke Kubota, 岡部嵩広 Takahiro Okabe, 大和恵子 Keiko Yamato. ED.PMF has slight background
  residue behind the letters at frames 671-836, 1235-1304 and 1890; its first build takes about 5 minutes and 1.9 GB of
  disk, then it is cached in `work/gfx/out/movie/`. The voice of one pair of tutorial choices (s004_05B94 to s004_060E0)
  was matched to its questions by order only.
- **Open bugs:** none.
- **Not verified:** keyboard input in the GUI PPSSPP (`tools/ppsspp/`, default key map); headless input is verified.
- **Waiting on the user:** nothing.
