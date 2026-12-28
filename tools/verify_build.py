"""verify_build.py: what the built ISO differs in from the dump, and the Japanese left in it. Exit 1 on either.

    python -X utf8 tools/verify_build.py [build/sekai-atashi_en.iso]

1. Image: only the listed files changed; outside file extents only directory records and the volume size.
2. Files: inside each rebuilt archive only text, font and graphics members changed, each only where the build may
   write (text slots, script strings, vacant font entries, the image redraw, the EBOOT hooks and code cave).
3. Every translated row is written in every copy, and no text slot the game reads still holds Japanese."""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arc
import check_rom
import english
import extract
import gfx
import gfx_movie
import iso9660
import rls
import strtokens

JAPANESE = re.compile("[぀-ゟ゠-ヺヽ-ヿ一-鿿ｦ-ﾟ]")
USRDIR = "/PSP_GAME/USRDIR/"
MOVIE = USRDIR + "MOVIE/ED.PMF"
EBOOT, SFO, PIC = "/PSP_GAME/SYSDIR/EBOOT.BIN", "/PSP_GAME/PARAM.SFO", "/PSP_GAME/PIC0.PNG"
FONT_CODES = (*strtokens.POOL, (strtokens.FIRST, strtokens.LAST), (english.NARROW, english.TIGHT + 0x5F))


def table(path):
    with open(path, "rb") as disc:
        return {p: (lba, size, pos) for p, lba, size, pos in iso9660.listing(disc)}


def content(disc, entry):
    disc.seek(entry[0] * 2048)
    return disc.read(entry[1])


def image(built, problems):
    """Changed files by path: (old bytes, new bytes). Also checks the bytes that belong to no file."""
    old, new = table(check_rom_path()), table(built)
    if old.keys() != new.keys():
        problems.append("the file list changed")
    changed, allowed = {}, [(16 * 2048 + 80, 16 * 2048 + 88)]
    with open(check_rom_path(), "rb") as a, open(built, "rb") as b:
        for path, entry in old.items():
            was, now = content(a, entry), content(b, new[path])
            if entry[2] != new[path][2]:
                problems.append(f"{path}: directory record moved")
            allowed.append((entry[2] + 2, entry[2] + 18))
            if was == now and entry[:2] == new[path][:2]:
                continue
            media = path.upper().endswith(arc.MEDIA_SUFFIXES)
            if not (path.startswith(USRDIR) and not media or path in (MOVIE, EBOOT, SFO, PIC)):
                problems.append(f"{path}: changed")
            changed[path] = was, now
            for lba, size, _ in (entry, new[path]):
                allowed.append((lba * 2048, lba * 2048 + (size + 2047) // 2048 * 2048))
        a.seek(0)
        b.seek(0)
        length = check_rom_path().stat().st_size
        allowed.sort()
        at = 0
        for start, end in [*allowed, (built.stat().st_size, built.stat().st_size)]:
            while at < start:
                n = min(start - at, 1 << 22)
                a.seek(at)
                b.seek(at)
                was, now = a.read(n), b.read(n)
                if at >= length:
                    was = bytes(n)
                if was.ljust(n, b"\0") != now:
                    problems.append(f"image changed outside any file, in {at:#x}-{at + n:#x}")
                at += n
            at = max(at, end)
    return changed


def check_rom_path():
    return extract.build.ROM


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


def font_problem(old, new):
    base = old.rstrip(b"\0")
    if len(new) < len(base):
        return "font shrank"
    ranges = [(0x44 + 4 * a, 0x44 + 4 * (b + 1)) for a, b in FONT_CODES]
    at = outside(old, new[:len(old)].ljust(len(old), b"\0"), ranges)
    return at and f"font changed at {at}"


def script_problem(old, new):
    a, b = rls.Script(old), rls.Script(new)
    if len(a.code) != len(b.code):
        return f"{len(a.code)} -> {len(b.code)} instructions"
    for x, y in zip(a.code, b.code):
        if x.op != y.op or [(k, v) for k, v in x.args if k == rls.W] != [(k, v) for k, v in y.args if k == rls.W]:
            return f"instruction {x.off:#x} changed"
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
    elif path.startswith(extract.EVENT):
        return script_problem(old, new)
    elif path.startswith(extract.MESSAGE):
        return message_problem(old, new, slots, rows)
    else:
        at = outside(old, new, [(s.offset, s.offset + s.size) for s in slots if s.key in rows])
    return at and f"changed outside its text slots at {at}"


def japanese(paths, path, new, slots, rows, problems):
    """Every slot of one built copy: nothing shown holds Japanese. A copy of an event script is checked against
    its primary elsewhere, so only the primary is parsed (a raw copy carries alignment padding)."""
    if path.startswith(extract.COPIES[extract.EVENT]):
        return
    if path.startswith(extract.EVENT):
        after = list(extract.events(paths[0][len(extract.EVENT):], new))
        if len(after) != len(slots):
            problems.append(f"{path}: {len(slots)} -> {len(after)} strings")
    elif slots[0].key.startswith("m"):
        after = list(extract.messages(int(slots[0].key[1:4]), new))
    else:
        after = slots
    for was, now in zip(slots, after):
        if was.reason:
            continue
        text = now.raw(new).decode(now.encoding)
        if JAPANESE.search(text):
            problems.append(f"{path} {was.key}: Japanese left: {text[:60]!r}")


def files(built, changed, problems):
    """Compare the members of every changed archive, then read every text slot of the built image."""
    rows = english.read_rows()
    old = dict(extract.leaves())
    new = dict(extract.leaves(built))
    if old.keys() != new.keys():
        problems.append("the archive member list changed")
    sources = {}
    for paths, data, slots in extract.sources(old.items()):
        if slots:
            sources.update({path: (paths, slots) for path in paths})
    redraw = gfx.Redraw()
    fonts = {*english.FONT_PATHS}
    counts = {"text": 0, "graphics": 0, "font": 0}
    for path, was in old.items():
        now = new.get(path)
        if now is None:
            continue
        drawn = redraw(was)
        if path in sources:
            paths, slots = sources[path]
            japanese(paths, path, now, slots, rows, problems)
        if was == now:
            if path in sources and any(rows.get(s.key, {}).get("en") not in (None, "", s.raw(was).decode(s.encoding))
                                       for s in sources[path][1]):
                problems.append(f"{path}: has English rows but did not change")
            if drawn != was:
                problems.append(f"{path}: an image was not redrawn")
            continue
        if path in fonts:
            counts["font"] += 1
            problem = font_problem(was, now)
        elif path in sources:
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
