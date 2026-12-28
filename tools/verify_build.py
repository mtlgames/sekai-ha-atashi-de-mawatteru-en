"""verify_build.py: what the built ISO differs in from the dump, and the Japanese left in it. Exit 1 on either.

    python -X utf8 tools/verify_build.py [build/sekai-atashi_en.iso]

1. Image: every byte equals the dump except the changed files (in place or appended, padding zero), their
   directory records (both byte orders, the expected place) and the volume size. The build's write log
   (<iso>.writes) passes romdiff.py: each write is as logged, none overlap, no change is unlogged.
2. Files: inside each rebuilt archive only text, font and graphics members changed, each only where the build may
   write (text slots, script strings and jump targets, font entries, the image redraw, the EBOOT hooks and cave).
3. Every row is read back from every copy and compared with the line it should hold, tokens resolved through both
   built fonts. A scan that does not use the extractor finds no Japanese in the text regions."""
import mmap
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arc
import check_rom
import dtbl
import english
import extract
import fontbin
import gfx
import gfx_movie
import iso9660
import rls
import romdiff
import strtokens

JAPANESE = re.compile("[぀-ゟ゠-ヺヽ-ヿ一-鿿ｦ-ﾟ]")
USRDIR = "/PSP_GAME/USRDIR/"
MOVIE = USRDIR + "MOVIE/ED.PMF"
EBOOT, SFO, PIC = "/PSP_GAME/SYSDIR/EBOOT.BIN", "/PSP_GAME/PARAM.SFO", "/PSP_GAME/PIC0.PNG"
VOLUME_SIZE = 16 * 2048 + 80
FONT_RANGES = [(0x44 + 4 * a, 0x44 + 4 * (b + 1)) for a, b in (*strtokens.POOL, (strtokens.FIRST, strtokens.LAST))]


def table(path):
    with open(path, "rb") as disc:
        return {p: (lba, size, pos) for p, lba, size, pos in iso9660.listing(disc)}


def check_rom_path():
    return extract.build.ROM


def sectors(size):
    return (size + 2047) // 2048


def may_change(path):
    media = path.upper().endswith(arc.MEDIA_SUFFIXES)
    return path.startswith(USRDIR) and not media or path in (MOVIE, EBOOT, SFO, PIC)


def layout(a, b, old, new):
    """(problems, changed files by path: (old bytes, new bytes), the ranges that may differ from the dump).

    a and b are the two images, old and new their directory listings."""
    problems, changed, allowed, appended, used = [], {}, [(VOLUME_SIZE, VOLUME_SIZE + 8)], [], []
    if old.keys() != new.keys():
        return ["the file list changed"], changed, allowed
    if len(b) % 2048 or len(b) < len(a):
        problems.append(f"image size {len(b)}")
    if b[VOLUME_SIZE:VOLUME_SIZE + 8] != iso9660.both(len(b) // 2048):
        problems.append("wrong volume size")
    for path, (lba, size, pos) in old.items():
        new_lba, new_size, new_pos = new[path]
        used.append((new_lba, new_lba + sectors(new_size), path))
        if pos != new_pos:
            problems.append(f"{path}: directory record moved")
            continue
        was, now = a[lba * 2048:lba * 2048 + size], b[new_lba * 2048:new_lba * 2048 + new_size]
        if was == now and (lba, size) == (new_lba, new_size):
            continue
        if was == now or not may_change(path):
            problems.append(f"{path}: changed")
            continue
        changed[path] = was, now
        fits = sectors(new_size) <= sectors(size)
        pad = sectors(size if fits else new_size)
        if fits and new_lba != lba:
            problems.append(f"{path}: moved although it fits in place")
        if not fits:
            appended.append((new_lba, pad, path))
        if b[pos + 2:pos + 18] != iso9660.both(new_lba) + iso9660.both(new_size):
            problems.append(f"{path}: the two byte orders of its directory record differ")
        if any(b[new_lba * 2048 + new_size:(new_lba + pad) * 2048]):
            problems.append(f"{path}: nonzero padding")
        allowed += [(pos + 2, pos + 18), (new_lba * 2048, (new_lba + pad) * 2048)]
    at = len(a) // 2048
    for lba, pad, path in sorted(appended):
        if lba != at:
            problems.append(f"{path}: appended at sector {lba}, expected {at}")
        at = lba + pad
    if at * 2048 != len(b):
        problems.append("the image does not end with its last appended file")
    used = sorted(span for span in used if span[1] > span[0])
    problems += [f"{p} overlaps {q}" for (_, end, p), (start, _, q) in zip(used, used[1:]) if start < end]
    at = 0
    for start, end in [*sorted(allowed), (len(b), len(b))]:
        while at < start:
            n = min(start - at, 1 << 22)
            if a[at:at + n].ljust(n, b"\0") != b[at:at + n]:
                problems.append(f"image changed where nothing may, in {at:#x}-{at + n:#x}")
            at += n
        at = max(at, end)
    return problems, changed, allowed


def image(built, problems):
    """Changed files by path, after the layout check and the range check of the build's write log."""
    log = built.with_suffix(".writes")
    with open(check_rom_path(), "rb") as old_file, open(built, "rb") as new_file:
        with mmap.mmap(old_file.fileno(), 0, access=mmap.ACCESS_READ) as a, \
                mmap.mmap(new_file.fileno(), 0, access=mmap.ACCESS_READ) as b:
            found, changed, _ = layout(a, b, table(check_rom_path()), table(built))
            problems += found
            if log.exists():
                errors = romdiff.check(a, b, set(), romdiff.load_writes(log))[0]
                problems += [f"{log.name}: {line[:200]}" for line in errors]  # a whole file's hex otherwise
            else:
                problems.append(f"no write log {log.name}: build again")
    return changed


def spans(old, new):
    """Offsets of the differing bytes of two equally long blocks."""
    step = 4096
    for start in range(0, len(old), step):
        a, b = old[start:start + step], new[start:start + step]
        if a != b:
            yield from (start + i for i, (x, y) in enumerate(zip(a, b)) if x != y)


def outside(old, new, ranges):
    """The first changed offset that no (start, end) range holds, or None."""
    if len(old) != len(new):
        return f"size {len(old)} -> {len(new)}"
    ranges = sorted(ranges)
    i = 0
    for at in spans(old, new):
        while i < len(ranges) and ranges[i][1] <= at:
            i += 1
        if i == len(ranges) or at < ranges[i][0]:
            return f"{at:#x}"
    return None


def pool_strings(data, problems, name):
    """{token: string} of a built FONT.BIN; each entry's width and place are checked, the rest of the pool is zero."""
    table_ = struct.unpack_from("<65536I", data, 0x44)
    out, taken, code = {}, [], strtokens.FIRST
    while code <= strtokens.LAST and table_[code]:
        at = table_[code]
        end = at + 4
        while data[end:end + 2] not in (b"\0\0", b""):
            end += 2
        text = data[at + 4:end].decode("utf-16le", errors="replace")
        stop = end + 2 + (-(end + 2 - at) % 4)
        if not any(a <= at and stop <= b for a, b in FONT_RANGES[:len(strtokens.POOL)]):
            problems.append(f"{name}: token {code:04X} points outside the pool")
        elif struct.unpack_from("<I", data, at)[0] != english.width(text):
            problems.append(f"{name}: token {code:04X} has the wrong width for {text!r}")
        out[chr(code)] = text
        taken.append((at, stop))
        code += 1
    if any(table_[code:strtokens.LAST + 1]):
        problems.append(f"{name}: a token after the first free one")
    for start, stop in FONT_RANGES[:len(strtokens.POOL)]:
        rest = bytearray(data[start:stop])
        for a, b in taken:
            if start <= a < stop:
                rest[a - start:b - start] = bytes(b - a)
        if any(rest):
            problems.append(f"{name}: bytes in the pool that no token uses")
    return out


def font_problem(old, new):
    """The built font is the dump's with the condensed letters, byte for byte, but for the pool and token entries."""
    want = english.with_condensed(fontbin.Font(old))
    if len(new) < len(want) or any(new[len(want):]):
        return f"size {len(new)}, expected {len(want)} and zeros"
    at = outside(want, new[:len(want)], FONT_RANGES)
    return at and f"glyph data changed at {at}"


def script_problem(old, new):
    """Same instructions, plain operands and entry words; every jump reaches the same instruction."""
    try:
        a, b = rls.Script(old), rls.Script(new)
    except (ValueError, struct.error) as e:
        return f"does not parse: {e}"
    if len(a.code) != len(b.code):
        return f"{len(a.code)} -> {len(b.code)} instructions"
    was = {c.off: i for i, c in enumerate(a.code)}
    now = {c.off: i for i, c in enumerate(b.code)}
    if now.get(b.header[0]) is None or now[b.header[0]] != was[a.header[0]] or a.header[1:8] != b.header[1:8] \
            or a.header[9:] != b.header[9:]:
        return "header entry words changed"
    for x, y in zip(a.code, b.code):
        if x.op != y.op or [k for k, _ in x.args] != [k for k, _ in y.args]:
            return f"instruction {x.off:#x} changed"
        for (kind, v), (_, w) in zip(x.args, y.args):
            if kind == rls.W and v != w:
                return f"instruction {x.off:#x}: operand {v:#x} -> {w:#x}"
            if kind == rls.T and (w not in now or now[w] != was[v]):
                return f"instruction {x.off:#x}: target {v:#x} -> {w:#x}, not the same instruction"
            if kind == rls.S and w != v and any(w[1]):  # the dump has a few dirty paddings of its own
                return f"instruction {x.off:#x}: nonzero bytes after a string"
    return None


def message_problem(old, new, slots, rows):
    after = list(extract.messages(int(slots[0].key[1:4]), new))
    if len(after) != len(slots):
        return f"{len(slots)} -> {len(after)} messages"
    for was, now in zip(slots, after):
        if not rows.get(was.key, {}).get("en") and was.raw(old) != now.raw(new):
            return f"{was.key} changed without English"
    return None


def text_problem(path, old, new, slots, rows):
    if path == extract.ELF:
        hooks = [entry for entry, _ in strtokens.HOOKS.values()] + [strtokens.WRAP[0]]
        ranges = [(s.offset, s.offset + s.size) for s in slots if s.key in rows]
        ranges += [(a - strtokens.BASE, a - strtokens.BASE + 8) for a in hooks]
        ranges.append((strtokens.CAVE - strtokens.BASE, strtokens.CAVE_END - strtokens.BASE))
        at = outside(old, new, ranges)
    elif path == extract.SFO:
        keys, _, count = struct.unpack_from("<III", old, 8)
        entry = next(20 + 16 * i for i in range(count)
                     if old.startswith(b"TITLE\0", keys + struct.unpack_from("<H", old, 20 + 16 * i)[0]))
        ranges = [(s.offset, s.offset + s.size) for s in slots] + [(entry + 4, entry + 8)]
        at = outside(old, new, ranges)
    elif path.startswith((extract.EVENT, extract.COPIES[extract.EVENT])):
        return script_problem(old, new)
    elif path.startswith(extract.MESSAGE):
        return message_problem(old, new, slots, rows)
    else:
        at = outside(old, new, [(s.offset, s.offset + s.size) for s in slots if s.key in rows])
    return at and f"changed outside its text slots at {at}"


class Plain:
    """A pool that leaves strings as they are: english.encode then gives the line with its tokens expanded."""

    def token(self, text):
        return text


def slots_of(path, data, slots):
    """The slots as this copy holds them: script and message strings move."""
    if path.startswith((extract.EVENT, extract.COPIES[extract.EVENT])):
        return list(extract.events(path.rsplit("/", 1)[1], data))
    if slots[0].key.startswith("m"):
        return list(extract.messages(int(slots[0].key[1:4]), data))
    return slots


def readback(path, old, new, slots, rows, pools, glyphs, problems):
    """Compare every slot of one built copy with the line it should hold. Returns the row ids read back in English
    and the pool strings they use."""
    seen, used = set(), set()
    try:
        after = slots_of(path, new, slots)
    except (ValueError, struct.error) as e:
        problems.append(f"{path}: cannot read back: {e}")
        return seen, used
    if len(after) != len(slots):
        problems.append(f"{path}: {len(slots)} -> {len(after)} strings")
        return seen, used
    for was, now in zip(slots, after):
        row = rows.get(was.key)
        english_ = bool(row and row["en"] and not was.reason)
        try:
            raw = now.raw(new)
            want = english.encode(was, row, Plain()) if english_ else was.raw(old)
            text = raw.decode(now.encoding)
            want_text = want.decode(was.encoding)
        except (ValueError, UnicodeError) as e:
            problems.append(f"{path} {was.key}: cannot read: {e}")
            continue
        if was.key.startswith("r") and english_:
            tokens = [c for c in text if strtokens.FIRST <= ord(c) <= strtokens.LAST]
            for c in tokens:
                strings = {pool.get(c) for pool in pools}
                if len(strings) != 1 or None in strings:
                    problems.append(f"{path} {was.key}: token {ord(c):04X} differs between the fonts or is missing")
                    break
                used |= strings
                text = text.replace(c, strings.pop())
            if len(text) > strtokens.LIMIT:
                problems.append(f"{path} {was.key}: {len(text)} characters expanded, the buffer holds {strtokens.LIMIT}")
        if text != want_text:
            problems.append(f"{path} {was.key}: holds {text[:60]!r}, expected {want_text[:60]!r}")
            continue
        if not was.reason and JAPANESE.search(text):
            problems.append(f"{path} {was.key}: Japanese left: {text[:60]!r}")
        if english_:
            seen.add(was.key)
            own = was.raw(old).decode(was.encoding)  # the original's own glyphless marks (U+F8F2) stay
            if lost := {c for c in text if c >= " " and c not in own and any(not f.table[ord(c)] for f in glyphs)}:
                problems.append(f"{path} {was.key}: no glyph for {sorted(lost)}")
    return seen, used


def counts_by_table(rows, sources, seen, problems):
    """Every row with English was read back in every copy. Returns {table: rows}."""
    want = {key for key, row in rows.items() if row["en"]}
    copies = {}
    for paths, slots in sources:
        for slot in slots:
            copies[slot.key] = paths
    out = {}
    for key in sorted(want):
        name = key.split("_")[0] if key[0] in "smr" else "system"
        out.setdefault(name, [0, 0])[0] += 1
        paths = copies.get(key, ())
        if paths and all(key in seen.get(path, ()) for path in paths):
            out[name][1] += 1
    problems += [f"{name}: {done} of {total} English rows are in every copy"
                 for name, (total, done) in out.items() if total != done]
    return {name: total for name, (total, _) in out.items()}


# Independent of the extractor: NUL-terminated runs of text-like characters holding Japanese.
RUN16 = re.compile("(?<![\\r\\n -~　-ヿ一-鿿＀-￯])[\\r\\n -~　-ヿ一-鿿＀-￯]+(?=\0)")
RUN932 = re.compile(rb"(?:[\r\n -~]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+(?=\0)")
MAPS = (0xA0E60, 0xE0E60)  # JIS <-> UTF-16 conversion tables of the EBOOT
DATA = (0x9C8AC, 0xE7814)  # its read-only and data sections; code before them is not text
# two-character pairs that are table values, not words (.data of the EBOOT)
ELF_VALUES = {0x9CE5C, 0xE54CC, 0xE54E4, 0xE6A0C}
GRID = range(16, 21)  # the kana pages of the name-entry grid, message table 42: input, not text
GRID_PATHS = ("042", "PROG_MESS_SMAIN.TBL")


def japanese_in(path, data):
    """[(offset, text)] in a decompressed text region, without the documented exceptions; None for other files."""
    wide = narrow_ = False
    lo, hi, skip = 0, len(data), []
    if path.startswith((extract.EVENT, extract.COPIES[extract.EVENT])):
        narrow_ = True
    elif path.startswith((extract.RECORD, extract.COPIES[extract.RECORD])):
        wide = True
    elif path.startswith((extract.MESSAGE, extract.COPIES[extract.MESSAGE], "TABLE_SUB_JP/PROG_MESS_")):
        wide = True
        if path.endswith(GRID_PATHS):
            bounds = dtbl.message_offsets(data)
            skip = [(bounds[GRID[0]], bounds[GRID[-1] + 1])]
    elif path == extract.ELF:
        wide = narrow_ = True
        (lo, hi), skip = DATA, [MAPS, *((at, at + 1) for at in ELF_VALUES)]
    elif path == extract.SFO:
        text = data.decode("utf-8", errors="replace")
        return [(0, text)] if JAPANESE.search(text) else []
    else:
        return None
    found = []
    if wide:
        text = data[:hi].decode("utf-16le", errors="replace")
        for m in RUN16.finditer(text, lo // 2):
            at = 2 * m.start()
            # ASCII bytes read in pairs look like kanji, and a real string is all in the game's JIS set
            if len(JAPANESE.findall(m[0])) < 2 or all(b == 0 or b in b"\r\n" or 32 <= b < 127
                                                      for b in data[at:2 * m.end()]):
                continue
            try:
                m[0].encode("cp932")
            except UnicodeEncodeError:
                continue
            found.append((at, m[0]))
    if narrow_:
        for m in RUN932.finditer(data, lo, hi):
            text = m[0].decode("cp932", errors="replace")
            if len(JAPANESE.findall(text)) >= 2 and "�" not in text:
                found.append((m.start(), text))
    return [(at, text) for at, text in found if not any(a <= at < b for a, b in skip)]


def files(built, changed, problems):
    """Compare the members of every changed archive, then read every text slot of the built image."""
    rows = english.read_rows()
    old = dict(extract.leaves())
    new = dict(extract.leaves(built))
    if old.keys() != new.keys():
        problems.append("the archive member list changed")
    sources, logical = {}, []
    for paths, data, slots in extract.sources(old.items()):
        if slots:
            logical.append((paths, slots))
            sources.update({path: (paths, slots) for path in paths})
    fonts = [p for p in english.FONT_PATHS if p in new]
    pools, glyphs = [], []
    for path in fonts:
        pools.append(pool_strings(new[path], problems, path))
        glyphs.append(fontbin.Font(new[path]))
        if problem := font_problem(old[path], new[path]):
            problems.append(f"{path}: {problem}")
    if len(fonts) != len(english.FONT_PATHS) or any(p != pools[0] for p in pools):
        problems.append("the two fonts do not hold the same tokens")
    redraw = gfx.Redraw()
    counts = {"text": 0, "graphics": 0, "font": 0, "scanned": 0}
    seen, used = {}, set()
    for path, was in old.items():
        now = new.get(path)
        if now is None:
            continue
        drawn = redraw(was)
        if path in sources:
            paths, slots = sources[path]
            seen[path], strings = readback(path, was, now, slots, rows, pools, glyphs, problems)
            used |= strings
        found = japanese_in(path, now)
        if found is not None:
            counts["scanned"] += 1
            problems += [f"{path} {at:#x}: Japanese in the text region: {text[:40]!r}" for at, text in found[:5]]
        if was == now:
            if drawn != was:
                problems.append(f"{path}: an image was not redrawn")
            continue
        if path in fonts:
            counts["font"] += 1
            continue
        if path in sources:
            counts["text"] += 1
            paths, slots = sources[path]
            primary = new[paths[0]]
            if path == paths[0]:
                problem = text_problem(path, was, now, slots, rows)
            else:
                problem = now.rstrip(b"\0") != primary.rstrip(b"\0") and f"differs from {paths[0]}"
        elif drawn != was:
            counts["graphics"] += 1
            problem = now != drawn and "differs from the redraw"
        else:
            problem = "unexpected change"
        if problem:
            problems.append(f"{path}: {problem}")
    redraw.finish()
    if pools and set(pools[0].values()) != used:
        problems.append(f"{len(set(pools[0].values()) - used)} pool strings no record uses")
    tables = counts_by_table(rows, logical, seen, problems)
    print(f"read back: {sum(tables.values())} English rows in {len(tables)} tables ({tables})")
    if changed.get(MOVIE, (b"", b""))[1] != gfx_movie.movie():
        problems.append("ED.PMF is not the movie with the English credits")
    if changed.get(PIC, (b"", b""))[1].rstrip(b"\0") != gfx.picture()[2].rstrip(b"\0"):
        problems.append("PIC0.PNG is not the redrawn picture")
    return counts


def main(argv):
    built = Path(argv[0] if argv else extract.build.OUT)
    check_rom.check()
    problems = []
    changed = image(built, problems)
    counts = files(built, changed, problems)
    for line in problems[:60]:
        print(line)
    print(f"{built.name}: {len(changed)} files changed, members: {counts}; {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
