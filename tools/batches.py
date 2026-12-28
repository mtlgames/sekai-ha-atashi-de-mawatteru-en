"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 3500]   work/tl/bNNN.tsv and build/terms_bNNN.txt for untranslated JP
    python -X utf8 tools/batches.py check [bNNN ...] [--overflow-out FILE]   a batch's output; with no batch, all
                                                          shipped English; FILE: only the lines over their box, for
                                                          a fit agent to shorten and `fix` to apply
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS]   review fixes, id<TAB>English rows from any
                                                          batches: check, then overwrite (--dry: check only); --since:
                                                          skip and list rows whose English changed after that pairs file
                                                          (default: the work/review/ one FILE is named after, as
                                                          fix_b012.tsv for b012.txt; `--since none` turns it off)
    python -X utf8 tools/batches.py lint                  whole script: check, and every JP line has English or a
                                                          script/keep_jp.txt line "id reason" (the one-command check)
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE [--lang2 FIELD]   reviewer pairs file, +-2 context lines;
                                                          --lang2 also lists each entry's FIELD (the existing translation)
    python -X utf8 tools/batches.py chapters [--synopsis docs/synopsis.md] [--out work/qa/story/chapters]
                                                          one story-pass file per chapter, in story order
    python -X utf8 tools/batches.py fit "text" [--box GROUP | --id ID]   width per line against that box's limit;
                                                          --id: that entry's limit and every check, as check runs them
    python -X utf8 tools/batches.py terms                 names and term families in 2+ batches missing from glossary.md

    python -X utf8 tools/batches.py names                 fill the record names from tbl/names.tsv
    python -X utf8 tools/batches.py sync                  after review fixes: every batch's output from the script's
                                                          English by id, then check them all; the translators' own
                                                          files are kept once, in work/tl/submitted/

Copied from the skill's assets/batches.py; the ADAPTER section is this game's (tests/test_batches.py covers it).
A line that occurs several times is batched once; merge and fix write its English to every copy.
Batch TSV: id, speaker, form, limit, JP. Output: work/tl/bNNN.out.tsv, id<TAB>English, every id once, same order
(or bNNN.out.json, one {"id": "English"} object in the same order).
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import english

ROOT =Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
STUB = 6  # a multi-line entry's last line shorter than this is an orphaned word
JAPANESE = re.compile(r"[぀-ヿ一-鿿]")
BLANK = " 　"

# ---- ADAPTER: this game's text format (tools/english.py lays the paragraphs out) ----
# [Name] starts a speaker, %Tddd typing speed, %wddd pause, %Cddd colour, %sddd inserted name.
TOKEN = re.compile(r"\[[^\]\n]*\]|%X[0-9]{4}|%[CTws][0-9]{3}|%n|\{\w+\}")
FREE = {"\\", "{lf}", "{cr}", english.BLANK}
VARIABLE = r"%s[0-9]{3}"
PRINTF = re.compile(r"%0?\d*[ds](?!\d)")
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "様": "-sama", "くん": "-kun"}
NEWLINE = "\\"
PADS = set()
WIDTH_UNIT = "px"
LISTS = set()
COLUMNS = {"id": "id", "jp": "jp", "en": "en", "speaker": "speaker", "box": "box"}
ENTRIES = "entries"
NAMES = ROOT / "tbl/names.tsv"  # record names, filled in by `batches.py names`
# record names that are also everyday words: hints for the translator, not enforced in running text
GENERIC = set("なし 砂漠 草原 荒地 沼地 火山 南の島 ロスト クリア リターン ホーンテッド ワープ 治療 睡眠 瀕死 混沌 熱血 "
              "封印 貫通 連打 癒し 突撃 雪の森 果樹園 牛肉 リボン ダミー 未定 未設定 開始の町 数珠玉 幽霊屋敷 山ブドウ "
              "宝箱を開ける ネコマタ 連続攻撃魔法反射 特殊攻撃 水ライム 火ライム 雪女 ゴブリキッド カタナ パンチ コーン ローブ スピア".split())


def docs():
    """(path, doc, entries) per script TSV; entries hold id, jp (with [Name] tags, no edge padding), en, box, raw."""
    loaded = []
    for path in sorted(SCRIPT.glob("*.tsv")):
        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f, **dialect(path))
            doc = {"fields": reader.fieldnames or [], "rows": list(reader)}
        if "jp" not in doc["fields"] or path.stem == "data":
            continue
        entries = []
        for row in doc["rows"]:
            jp = english.jp_view(row["jp"]).strip("\\ 　") if row["box"] == "dialogue" else row["jp"].strip(" 　")
            entries.append({"id": row["id"], "jp": jp, "en": row["en"], "box": row["box"], "raw": row["jp"], "_row": row})
        loaded.append((path, doc, entries))
    yield from loaded


def dialect(path):
    """TSV is plain tabs, no quoting."""
    return dict(delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None)


def write_doc(path, doc):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, doc["fields"], lineterminator="\n", **dialect(path))
        w.writeheader()
        w.writerows(doc["rows"])


def needs_english(entry):
    """Any dialogue row with a speaker tag or Japanese; elsewhere only rows holding Japanese."""
    if entry.get("en"):
        return False
    return "[" in entry["jp"] or bool(JAPANESE.search(TOKEN.sub("", entry["jp"])))


def group_of(entry):
    return entry["id"]


def twin_key(entry):
    """Rows with the same key carry the same English."""
    return entry["raw"], entry["box"]


def name_rows():
    return [tuple(line.split("\t")) for line in NAMES.read_text(encoding="utf-8").splitlines()[1:]]


def entry_key(entry):
    return entry["id"]


def row_of(entry, en=None):
    """The row dict tools/english.py lays out."""
    return {"id": entry["id"], "jp": entry["raw"], "box": entry["box"], "en": entry["en"] if en is None else en}


def limit_label(entry):
    """The window: pixels x lines (px is about 10 per character)."""
    if entry["box"] == "dialogue":
        style = english.style(row_of(entry))
        return {1: "", 3: "sign 208px x3", 7: "narration 432px"}[style]
    if entry["raw"] and entry["id"][0] in "mr" or entry["box"] == "choice":
        return " ".join(f"{px}px x{n}" for _, px, n in english.limits(row_of(entry))[:1])
    return ""


def lines(en):
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def width(line, entry):
    return english.width(line)


def width_problems(entry, en):
    """Lay the text out as the build does and compare it with every window it is shown in."""
    if not entry:
        return []
    row, out = row_of(entry, en), []
    if "%" in TOKEN.sub("", PRINTF.sub("", en)) and entry["box"] == "dialogue":
        out.append("bare % (it starts a control code; write the word percent)")
    if entry["box"] == "dialogue":
        text = english.compose(row, en)
        if len(text) > 2000:
            out.append(f"{len(text)} characters, buffer holds 2000")
        limit, _ = english.boxes()[english.STYLE_GROUP[english.style(row)]]
        shown = english.pages(row, en)
        if wide := [t for _, t in shown if english.width(t) > limit]:
            out.append(f"a word or line wider than {limit} px: {wide[0]!r}")
        have = -(-len(shown) // english.PAGE)
        want = max(1, -(-len(english.compose_jp(row)) // english.PAGE))
        if entry["id"].startswith("s000") and have > want:
            out.append(f"{len(shown)} lines, battle talk holds {want * 3} here")
        if english.style(row) == 7 and len(shown) > max(2, entry["raw"].count("\\") + 1):
            out.append(f"{len(shown)} narration lines, at most 2")
        return out
    if entry["box"] == "choice":
        if len(en) > 31 or english.width(en) > english.boxes()["choice"][0]:
            out.append(f"choice of {len(en)} characters, {english.width(en)} px (limits 31, 156)")
    elif entry["id"][0] == "r":
        if entry["box"].endswith(english.WORDS):
            if bad := english.overflow(row, english.narrow(en)):
                out.append(f"too long for {', '.join(bad)} even condensed")
            words = len(re.findall(r"\S+", en.replace("\\", " "))) + en.count("\\")
            cap = english.capacity(entry["id"], entry["box"])
            if words > cap:
                out.append(f"{words} words, the field holds {cap}")
        elif (w := english.width(english.fitted(en, row))) > (px := english.limits(row)[0][1]):
            out.append(f"{w} px condensed, over {px}")
    elif entry["id"][0] == "m":
        px, rows = english.limits(row)[0][1:]
        parts = re.split(r"\{lf\}|\\", english.fitted(en, row).rstrip("\\"))
        if max(map(english.width, parts)) > px:
            out.append(f"{max(map(english.width, parts))} px condensed, over {px}")
        if len(parts) > max(rows, len(re.split(r"\{lf\}|\\", entry["raw"].rstrip("\\")))):
            out.append(f"{len(parts)} lines")
    else:
        size = int(entry["_row"]["bytes"])
        used = len(en.replace("{lf}", "\n").replace("[FE]", ".").encode("utf-8" if entry["box"] == "xmb" else "cp932"))
        if used >= size:
            out.append(f"{used} bytes, the slot holds {size - 1}")
        px = english.limits(row)[0][1]
        if (w := max(english.width(p.replace("[FE]", " ").replace("%s", "9999 KB")) for p in en.split("{lf}"))) > px:
            out.append(f"{w} px, over {px}")
    return out


def story(synopsis):
    """[(chapter, entries)]: under a `## heading`, `scripts: s002:00000-0A000 r017 ..` (file, optional offset range)."""
    files, out, heading = {p.stem: es for p, _, es in docs()}, [], None
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and line.lower().startswith("scripts:"):
            out.append((heading, []))
            for part in line.split(":", 1)[1].split():
                name, _, span = part.partition(":")
                lo, hi = (int(x, 16) for x in span.split("-")) if span else (0, 1 << 32)
                out[-1][1].extend(e for e in files[name] if not span or lo <= int(e["id"].split("_")[1], 16) < hi)
    return out


def encodable(char):
    """ASCII, or a symbol the Shift-JIS script and the font both have."""
    if " " <= char <= "~":
        return True
    try:
        char.encode("cp932")
    except UnicodeEncodeError:
        return False
    return char in SYMBOLS


SYMBOLS = set("☆★♪×○△□◎●■※←→↑↓’①②③④⑤⑥⑦⑧⑨")


def fill_names():
    """Fill record names (and any untranslated row whose whole text is one) from tbl/names.tsv."""
    table = dict(name_rows())
    new, missing = {}, set()
    for _, _, entries in docs():
        for e in entries:
            if e["id"][0] != "r" or e["box"].endswith(english.WORDS):
                continue
            if e["jp"] in table:
                new[e["id"]] = table[e["jp"]]
            elif re.search(r"\d|[０-９]", e["jp"]) and (en := spare(e["jp"])):
                new[e["id"]] = en
            elif needs_english(e):
                missing.add(e["jp"])
    merge(new, True)
    print(f"no name for: {sorted(missing)}" if missing else "every record name filled")
    return bool(missing)


def sync():
    """Rewrite work/tl/bNNN.out.tsv from script/ and return the batch names."""
    entries, names = index(), [p.stem for p in existing()]
    (TL / "submitted").mkdir(exist_ok=True)
    for name in names:
        out = TL / f"{name}.out.tsv"
        kept = TL / "submitted" / out.name
        if out.exists() and not kept.exists():
            kept.write_bytes(out.read_bytes())
        out.write_text("".join(f"{r[0]}\t{entries[r[0]]['en']}\n" for r in read_tsv(TL / f"{name}.tsv")),
                       encoding="utf-8", newline="\n")
    return names


def spare(jp):
    """Unused numbered records: 武器８０, スライムの技１２７, リザーブ１０, 食材１７, 食材へ移動０１."""
    for form, en in {"武器": "Weapon", "スライムの技": "Slime Skill", "リザーブ": "Reserve", "食材": "Ingredient",
                     "食材へ移動": "Moved to Food"}.items():
        if m := re.fullmatch(form + r"([0-9０-９]+)", jp):
            return f"{en} {int(m[1])}"
    return ""
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング, くも isn't in ぼくも."""
    jp = jp.replace(" / ", "")
    if term not in jp:  # past 512 terms re's cache overflows and every call compiles: lint took minutes
        return False
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables. The
    "## Phrasing (from play)" table (| Avoid | Prefer | why | from |, humanqa.py rule) gives ([], [prefer], avoid):
    no JP form, so its Avoid applies to every line."""
    rows = []
    if not GLOSSARY.exists():
        return rows
    phrasing = False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            phrasing = line.strip() == "## Phrasing (from play)"
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if phrasing:
            if line.startswith("|") and cells[0] not in ("Avoid", "") and not set(cells[0]) <= set("-: "):
                rows.append(([], [cells[1]] if len(cells) > 1 and cells[1] else [],
                             [x.strip() for x in cells[0].split("/") if x.strip()]))
            continue
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            # commas too: "Bran, Plann" read as one form never matched, so the Avoid check passed silently
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    known = {j for jps, _, _ in rows for j in jps}
    for jp, en in name_rows():  # singular or plural in running text
        if jp not in known and jp not in GENERIC and len(jp) > 2:
            rows.append(([jp], [en, re.sub(r"ies$", "y", en), re.sub(r"s$", "", en), re.sub(r"y$", "ies", en),
                                re.sub(r"f$", "ves", en)], []))
    return rows


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"] if TOKEN.sub("", jp).strip(BLANK) else []  # blank padding stays blank
    out = []
    plain = TOKEN.sub("", en)
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n" and not JAPANESE.match(c)}):
        out.append(f"unencodable characters {bad}")
    padded = [TOKEN.sub(lambda m: " " if m[0] in PADS else m[0], t) for t in (jp, en)]
    # PADS count only as leading: a centring pad code; trailing pads of a fixed-width field are the build's job
    for side, cut, (j, e) in (("leading", str.lstrip, padded), ("trailing", str.rstrip, (jp, en))):
        if cut(j, BLANK) != j and cut(e, BLANK) == e:  # a pad the layout needs was lost; an added one centres
            out.append(f"{side} blank differs from the JP")
    if re.search(r"\\u[0-9a-fA-F]{4}", en) or "\t" in en:
        out.append("escape sequence or tab in the English")
    # beet: descs padded with spaces to a measured wrap of 36 split words in a box that wraps at 38
    if re.search(r" {3,}", plain.strip(BLANK)) and not re.search(f"[{BLANK}]{{2,}}", jp):
        out.append("run of spaces inside the English (padding to force a wrap? use the line-break code)")
    want = Counter(t.lower() for t in TOKEN.findall(jp) if not free(t))  # [color 0f] == [color 0F]
    have = Counter(t.lower() for t in TOKEN.findall(en) if not free(t))
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    # only where the JP has conversions: elsewhere an English "100%" is plain text (guardian, printed by shot)
    if (fmt := [c[-1] for c in PRINTF.findall(jp)]) and fmt != [c[-1] for c in PRINTF.findall(en)]:
        out.append(f"printf conversions differ: JP {fmt} EN {[c[-1] for c in PRINTF.findall(en)]}")
    if re.search(VARIABLE + r"(st|nd|rd|th)\b", en):
        out.append('ordinal suffix after a variable (write "No. [var]")')
    jp_plain = TOKEN.sub("", jp)
    en_terms = " ".join(TOKEN.sub(lambda m: " " if free(m[0]) else m[0], en).replace(NEWLINE, " ").split()).lower()
    left, found = jp_plain, set()  # longest name first: ネコマタ退治 is a quest, not a ネコマタ
    for j in sorted({j for jps, _, _ in terms for j in jps if j in jp_plain}, key=len, reverse=True):
        if has_term(left, j):
            found.add(j)
            left = left.replace(j, "|")
    for jps, ens, avoid in terms:
        hit = any(j in found for j in jps)
        if hit and not any(" ".join(e.split()).lower() in en_terms for e in ens):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        # only where the JP names the term: "Gang" the English word is no misspelt Gangr (gloria-union-en)
        if not jps:  # a Phrasing rule from play: any case, phrases that start or end in punctuation too
            out += [f"phrasing Avoid: {a}" + (f" (prefer {ens[0]})" if ens else "") for a in avoid
                    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", en, re.I)]
            continue
        out += [f"glossary Avoid: {a}" for a in avoid if (hit or not any(jps)) and re.search(rf"\b{re.escape(a)}\b", en)]
    # only right after a glossary name: お疲れさん, みなさん, 許さん are no honorifics (52 false hits on guardian);
    # a glossary row for name + honorific (a title: 海賊王様 | Pirate King) rules that pair itself
    names = [j for jps, _, _ in terms for j in jps]
    for jp_form, en_form in HONORIFICS.items():
        if any(n + jp_form in jp_plain and n + jp_form not in names for n in names) and en_form.lower() not in en.lower():
            out.append(f"honorific {jp_form} needs {en_form}")
    if entry.get("box") in LISTS and len(lines(en)) != len(lines(jp)):  # a reflow joined records: blank rows in game
        out.append(f"list has {len(lines(en))} lines, JP {len(lines(jp))}")
        return out + width_problems(entry, en)
    return out + width_problems(entry, en) + stub(en, jp)


def free(token):
    return token == NEWLINE or token in FREE or token in PADS or any(f.endswith(":") and token.startswith(f) for f in FREE)


def stub(en, jp=""):
    """An orphaned last word of a wrapped paragraph ("vũ / trụ."). Not one: a line holding a variable (it draws a
    name or number), punctuation only ("...."), a line after a finished sentence, one not starting lowercase (a cry
    "Huh?", a name, a line under a speaker label), or a fixed layout whose JP last line is as short ("Attack / up")."""
    shown = [line.strip() for line in lines(re.sub(VARIABLE, "\0", en)) if line.strip()]
    if len(shown) < 2 or len(shown[-1]) >= STUB:
        return []
    jp_shown = [line.strip(BLANK) for line in lines(jp) if line.strip(BLANK)]
    if len(jp_shown) > 1 and len(jp_shown[-1]) <= STUB:
        return []
    last, prev = shown[-1], shown[-2]
    if "\0" in last or not re.search(r"\w", last) or prev[-1] in ".!?…‼:" or not last[0].islower():
        return []
    return [f"stub last line {last!r}"]


def index():
    result = {}
    for _, _, entries in docs():
        for e in entries:
            key = entry_key(e)
            if key in result:
                raise ValueError(f"duplicate batch key {key!r}: repeated within one file: supply a unique addr or adapt entry_key")
            result[key] = e
    return result


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work."""
    index()  # reject ambiguous ids before writing any batches
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    groups, twins = {}, {twin_key(e) for i, e in index().items() if i in taken}
    for _, _, entries in docs():
        for e in entries:
            if needs_english(e) and entry_key(e) not in taken and twin_key(e) not in twins:
                twins.add(twin_key(e))
                groups.setdefault(group_of(e), []).append(e)
    batches, cur, chars = [], [], 0
    for group in groups.values():
        c = sum(len(TOKEN.sub("", e["jp"])) for e in group)
        if cur and (chars + c > size or len(cur) + len(group) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        cur += group
        chars += c
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} already exists")
        rows = [f"{entry_key(e)}\t{e.get('speaker', '')}\t{e.get('box', '')}\t{limit_label(e)}\t{e['jp']}" for e in batch]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        jps = " ".join(TOKEN.sub("", e["jp"]) for e in batch)
        used = [(j, ens[0]) for jpl, ens, _ in terms for j in jpl if has_term(jps, j)]
        # the user's phrasing rulings (glossary Phrasing table): every batch, checked by check
        never = [f"never write\t{a}" + (f"  (write: {ens[0]})" if ens else "") for jpl, ens, av in terms if not jpl
                 for a in av]
        (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{j}\t{e}\n" for j, e in used)
                                                      + "".join(f"{x}\n" for x in never)
                                                      or "(no glossary terms in this batch)\n", encoding="utf-8", newline="\n")
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def read_out(batch):
    """[(id, English)] from bNNN.out.tsv, else bNNN.out.json ({"id": "English"}); [] when neither exists."""
    tsv, js = TL / f"{batch}.out.tsv", TL / f"{batch}.out.json"
    if tsv.exists():
        return [(r[0], "\t".join(r[1:])) for r in read_tsv(tsv)]
    if not js.exists():
        return []
    rows = list(json.loads(js.read_text(encoding="utf-8")).items())
    if bad := [k for k, v in rows if not isinstance(v, str)]:
        sys.exit(f"{js}: values must be strings: {bad[:8]}")
    return rows


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = read_out(batch)
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    for eid, en in rows:
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written."""
    entries = index()
    twins = {twin_key(entries[i]): en for i, en in new.items()}
    new = {**{i: twins[twin_key(e)] for i, e in entries.items() if twin_key(e) in twins}, **new}
    if not overwrite:
        for _, _, entries in docs():
            for e in entries:
                if entry_key(e) in new and e.get("en") and e["en"] != new[entry_key(e)]:
                    sys.exit(f"{e['id']} would lose {e['en']!r}: pass --overwrite if that is meant")
    changed = 0
    for path, doc, entries in docs():
        touched = False
        for e in entries:
            if entry_key(e) in new and e.get("en") != new[entry_key(e)]:
                if "_row" in e:
                    e["_row"][COLUMNS["en"]] = new[entry_key(e)]
                else:
                    e["en"] = new[entry_key(e)]
                    if "status" in e:  # a format without the field doesn't get one per merged entry
                        e["status"] = "done"
                touched = True
                changed += 1
        if touched:
            write_doc(path, doc)
    print(f"merged: {changed} entries changed")


def check_all(entries, terms, strict):
    """All shipped English; strict (lint) also fails JP with no English unless script/keep_jp.txt lists it."""
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e.get("en") for p in problems(e, e["en"], terms)]
    if strict:
        path = SCRIPT / "keep_jp.txt"
        rows = [line.split(None, 1) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        keep = {r[0] for r in rows if r and not r[0].startswith("#")}
        bad += [f"keep_jp.txt: {r[0]}: no reason" for r in rows if len(r) == 1 and not r[0].startswith("#")]
        bad += [f"{i}: no English (if meant, add `{i} <reason>` to script/keep_jp.txt)" for i, e in entries.items()
                if needs_english(e) and i not in keep and e["id"] not in keep]
    print(f"{len(entries)} entries, {len(bad)} problems")
    print("\n".join(bad[:200]))
    return 1 if bad else 0


def overflow(path, rows, entries):
    """id, limit, problem, JP, English for each line over its box: the fit agent's whole input, nothing that fits."""
    out = [f"{i}\t{limit_label(entries[i])}\t{'; '.join(w)}\t{entries[i]['jp']}\t{en}" for i, en in rows
           if i in entries and en and (w := width_problems(entries[i], en))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines over their box to {path}")


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the pairs file `since` was written (script first, else the batch output it
    showed), and the fresh rest; a row the pairs file didn't cover counts as fresh."""
    seen = dict(r[:2] for r in read_tsv(ROOT / f"{since}.hashes"))
    now = {k: v for p in existing() for k, v in read_out(p.stem)}
    now.update((k, e["en"]) for k, e in index().items() if e.get("en"))
    old = [r for r in rows if r[0] in seen and now.get(r[0], "") != r[1] and digest(now.get(r[0], "")) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def reviewed(name):
    """The pairs file a fix file's name points to (fix_b012.tsv -> work/review/b012.txt), or None: story, polish and
    term fixes come from no pairs file and are never held back."""
    stems = [p.name[:-len(".txt.hashes")] for p in (ROOT / "work/review").glob("*.txt.hashes")]
    hits = [s for s in stems if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9-])", Path(name).stem)]
    return f"work/review/{max(hits, key=len)}.txt" if hits else None


def pairs(names, out, lang2=None):
    """Reviewer pairs file: `>> id | JP` / EN for each batch entry, neighbours within 2 lines as context.
    EN is the batch output until the script holds something newer: after a merge and fixes the output is old text."""
    want, new = set(), {}
    for b in names:
        want |= {r[0] for r in read_tsv(TL / f"{b}.tsv")}
        made = max((f.stat().st_mtime for f in TL.glob(f"{b}.out.*")), default=0)
        new.update((k, (v, made)) for k, v in read_out(b))
    text, english = [], {}
    for path, _, entries in docs():
        keys, edited = [entry_key(e) for e in entries], path.stat().st_mtime
        for k, e in zip(keys, entries):
            v, made = new.get(k, ("", 0))
            english[k] = v if v and (made >= edited or not e.get("en")) else e.get("en") or ""
        show = sorted({j for n, k in enumerate(keys) if k in want for j in range(max(0, n - 2), min(len(keys), n + 3))})
        if show:
            text.append(f"## {path.relative_to(SCRIPT).as_posix()}")
        for j, n in enumerate(show):
            if j and n != show[j - 1] + 1:
                text.append("   ...")
            e, k = entries[n], keys[n]
            text.append(f"{'>>' if k in want else '  '} {k} | {e['jp']}")
            text.append(f"   {english[k]}")
            if lang2:
                text.append(f"   [{lang2}] {e.get(lang2, '')}")
    text.append(f"## END - {len(want)} entries")  # reviewers stop after one Read pass; this tells them they did
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    # the English each reviewed line had, so `fix --since` won't put a fix over a line edited after the review
    shown = {k: english.get(k, "") for k in want}
    (out.parent / f"{out.name}.hashes").write_text("".join(f"{k}\t{digest(v)}\n" for k, v in sorted(shown.items())),
                                                   encoding="utf-8", newline="\n")
    print(f"{len(want)} entries to {out}")
    return 0


def chapters(synopsis, out):
    """One file per chapter for the story pass, `>> id | speaker | JP` / EN in story order (story() maps them)."""
    out.mkdir(parents=True, exist_ok=True)
    placed, written = set(), set()
    for n, (name, entries) in enumerate(story(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "chapter"
        path = out / f"{n:02d}_{slug}.txt"
        rows = [f">> {entry_key(e)} | {e.get('speaker', '')} | {e['jp']}\n   {e.get('en', '')}\n" for e in entries if e.get("jp")]
        path.write_text("".join(rows) + f"## END - {len(rows)} entries\n", encoding="utf-8", newline="\n")
        placed |= {entry_key(e) for e in entries}
        written.add(path.name)
    lost = [k for k, e in index().items() if e.get("jp") and k not in placed]
    stray = sorted(p.name for p in out.glob("*.txt") if p.name not in written)
    print(f"{len(written)} chapters in {out}")
    if stray:
        print(f"warning: old chapter files not written this run: {stray[:8]}")
    if lost:
        print(f"{len(lost)} entries in no chapter (add `scripts:` globs to {synopsis}): {lost[:8]}")
    return 1 if lost or not written else 0


def fit(text, box=None, key=None):
    """Dry run for translators: width per line against the limit of an entry in that box; with key, that entry's
    own limit and every check problems() runs (codes, glossary, stub against its JP), as check would see it."""
    entry = index().get(key) if key else next((e for e in index().values() if e.get("box") == box), None) if box else {}
    if entry is None:
        sys.exit(f"no entry {key!r}" if key else f"no entry has box {box!r}")
    for line in lines(text):
        print(f"{width(line, entry):5}  {line}")
    bad = problems(entry, text, glossary()) if key else width_problems(entry, text) + stub(text)
    print(f"limit {limit_label(entry) or 'none'}: " + ("; ".join(bad) or "OK"))
    return 1 if bad else 0


def terms():
    """Katakana runs, 『』/「」 names and 弱/中/強, 小/中/大 families in 2+ batches that glossary.md lacks."""
    known = {j for jps, _, _ in glossary() for j in jps}
    seen, tiers = {}, {}
    for p in existing():
        jp = "\n".join(r[-1] for r in read_tsv(p))
        found = {t.strip("・") for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}", jp)}
        found |= {a or b for a, b in re.findall(r"『([^』\n]{1,12})』|「([^」。、！？…\n]{1,12})」", jp)}
        for t in found - known:
            seen.setdefault(t, set()).add(p.stem)
        for stem, tier in re.findall(r"([ァ-ヺー]{2,}|[一-鿿]{2,})([弱中強小大])", jp):
            tiers.setdefault(stem, {}).setdefault(tier, set()).add(p.stem)
    for stem, by in tiers.items():
        for family in ("弱中強", "小中大"):
            got = [t for t in family if t in by]
            if len(got) > 1 and not any(stem in j for j in known):
                seen[f"{stem}{'/'.join(got)}"] = set().union(*(by[t] for t in got))
    rows = sorted(((len(b), t, sorted(b)) for t, b in seen.items() if len(b) > 1), key=lambda r: (-r[0], r[1]))
    for n, t, b in rows:
        print(f"{t}\t{n} batches\t{' '.join(b[:6])}")
    print(f"{len(rows)} terms in 2+ batches missing from {GLOSSARY.name}")
    return 0


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if "-h" in argv or "--help" in argv:  # also `batches.py split --help`: never run a subcommand by accident
        print(__doc__)
        return 0
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        return split(int(args[args.index("--size") + 1]) if "--size" in args else 3500)
    if cmd == "names":
        return fill_names()
    if cmd == "terms":
        return terms()
    if cmd == "fit":
        box, key = opt(args, "--box"), opt(args, "--id")
        return fit(" ".join(args), box, key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--synopsis", "docs/synopsis.md"), ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out, lang2 = opt(args, "--out"), opt(args, "--lang2")
        if not out or not args:
            sys.exit(__doc__)
        return pairs(args, ROOT / out, lang2)
    if cmd == "fix":  # a reviewer's corrections across batches: merge takes only whole batches
        dry, since = "--dry" in args, opt(args, "--since")
        names = [a for a in args if a != "--dry"]
        if len(names) != 1:
            sys.exit(__doc__)
        rows = [(r[0], "\t".join(r[1:])) for r in read_tsv(ROOT / names[0])]
        since = since or reviewed(names[0])
        if since and since != "none":
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, English changed since {since} was reviewed (review them again; "
                      "--since none writes them anyway):")
                print("\n".join(f"  {i}" for i, _ in old))
        entries, terms_ = index(), glossary()
        bad = [f"{i}: {p}: {en!r}" for i, en in rows
               for p in (problems(entries[i], en, terms_) if i in entries else ["unknown id"])]
        print(f"{names[0]}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if not bad and not dry:
            merge(dict(rows), True)
        return 1 if bad else 0
    if cmd == "sync":
        cmd, args = "check", sync()
    overwrite = "--overwrite" in args
    over = opt(args, "--overflow-out")
    names = [a for a in args if a != "--overwrite"]
    entries, terms_ = index(), glossary()
    if over:
        overflow(ROOT / over, [r for b in names for r in read_out(b)] if names else
                 [(i, e.get("en", "")) for i, e in entries.items()], entries)
    if cmd == "lint" or cmd == "check" and not names:
        return check_all(entries, terms_, cmd == "lint")
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed = 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms_)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if cmd == "merge" and not bad:
            merge(rows, overwrite)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
