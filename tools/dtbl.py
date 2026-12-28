"""The game's text tables (all UTF-16LE).

DTBL record table (TABLE/ALL_TBL members): "DTBL", u32 size, u32 count, then `count` fixed-size records;
size = 12 + count * record size. Names and descriptions are fixed-width NUL-terminated fields inside a record.

Message table (TABLE_SUB_JP): u32 string offsets, then "DTBL", u32 size, u32 count, NUL-terminated strings;
offsets are from the start of the file.
"""
import pathlib
import re
import struct

ROOT = pathlib.Path(__file__).resolve().parent.parent
UNPACKED = ROOT / "work/unpacked"
JP = re.compile("[\u3041-\u30ff\u4e00-\u9fff]")

# ALL_TBL member -> (stride, (byte offset, slot bytes including NUL, field)...).
# Binary columns are excluded even when they happen to decode as printable words.
FIELDS = {
    0: (128, (0, 28, "name"), (28, 8, "counter"), (36, 84, "description")),
    2: (136, (0, 24, "name"), (24, 84, "description")),
    5: (104, (4, 20, "name"), (24, 44, "description")),
    6: (72, (0, 20, "name"), (28, 44, "description")),
    7: (60, (0, 32, "name")),
    12: (212, (0, 40, "name"), (44, 168, "description")),
    14: (116, (0, 28, "name"), (28, 84, "description")),
    15: (108, (0, 20, "name"), (20, 84, "description")),
    16: (60, (4, 44, "name")),
    17: (72, (0, 24, "name")),
    18: (124, (0, 124, "description")),
    23: (60, (4, 44, "name")),
    24: (324, (0, 28, "name"), (28, 44, "source"), (72, 244, "description")),
    25: (24, (0, 20, "name")),
    33: (140, (0, 20, "name"), (20, 84, "description")),
    34: (56, (0, 24, "name"), (24, 16, "short")),
    35: (108, (0, 20, "name"), (20, 84, "description")),
}
BINARY = {3, 4, 8, 9, 10, 11, 13, 19, 20, 21, 22, 28, 29, 30, 31, 32}


def records(data):
    """[record bytes] of a DTBL record table."""
    assert data[:4] == b"DTBL", "not a DTBL table"
    size, count = struct.unpack_from("<II", data, 4)
    reclen, rest = divmod(size - 12, count)
    assert not rest, f"size {size} is not 12 + {count} records"
    return [data[12 + i * reclen:12 + (i + 1) * reclen] for i in range(count)]


def text_at(rec, start):
    """The NUL-terminated UTF-16 string at byte `start`, or None if it is not readable text."""
    end = start
    while end + 1 < len(rec) and rec[end:end + 2] != b"\0\0":
        end += 2
    try:
        s = rec[start:end].decode("utf-16le")
    except UnicodeDecodeError:
        return None
    ok = all(c in "\r\n" or " " <= c <= "~" or "\u2000" <= c <= "\u30ff" or "\u4e00" <= c <= "\u9fff"
             or "\uff00" <= c <= "\uffef" for c in s)
    return s if ok else None


def text_fields(recs):
    """[(byte offset, field width in bytes)] of the columns that hold Japanese text.

    A field starts where the two bytes before are zero (or the record start) in every record holding Japanese
    there; its width runs to the next byte column that is used by any record outside this string's padding.
    """
    reclen = len(recs[0])
    starts = []
    for off in range(0, reclen - 1, 2):
        hits = [text_at(r, off) for r in recs]
        jp = [s for s, r in zip(hits, recs) if s and JP.search(s) and (off == 0 or r[off - 2:off] == b"\0\0")]
        if len(jp) >= max(1, len(recs) // 20):
            starts.append(off)
    fields = []
    for off in starts:
        if fields and off < fields[-1][0] + fields[-1][1]:
            continue
        end = off
        longest = max(len((text_at(r, off) or "").encode("utf-16le")) for r in recs)
        end = off + longest + 2
        while end + 1 < reclen and all(r[end:end + 2] == b"\0\0" for r in recs):
            end += 2
        fields.append((off, end - off))
    return fields


def message_offsets(data):
    """Every message start followed by the logical end, excluding archive alignment."""
    first, = struct.unpack_from("<I", data)
    header = first - 12
    magic, size, count = struct.unpack_from("<4sII", data, header)
    end = header + size
    if (magic != b"DTBL" or header != 4 * (count + 1) or data[header-4:header] != bytes(4)
            or end > len(data) or any(data[end:])):
        raise ValueError("invalid message table header or padding")
    bounds = struct.unpack_from(f"<{count}I", data) + (end,)
    for start, stop in zip(bounds, bounds[1:]):
        if start % 2 or stop % 2 or stop <= start or data[stop-2:stop] != bytes(2):
            raise ValueError(f"invalid message range {start}:{stop}")
    return bounds


def messages(data):
    bounds = message_offsets(data)
    out = [data[start:stop].decode("utf-16le").rstrip("\0") for start, stop in zip(bounds, bounds[1:])]
    return out, len(bounds) - 1


def main():
    for f in sorted((UNPACKED / "TABLE/ALL_TBL.BIN.GZ").iterdir()):
        data = f.read_bytes()
        if data[:4] != b"DTBL":
            print(f.name, "not DTBL", len(data))
            continue
        recs = records(data)
        fields = FIELDS.get(int(f.name), ())[1:]
        sample = [text_at(recs[min(1, len(recs) - 1)], o) for o, _, _ in fields]
        print(f.name, "records", len(recs), "size", len(recs[0]), "fields", fields, sample[:3])
    for f in sorted((UNPACKED / "TABLE_SUB_JP").rglob("*")):
        if f.is_file():
            out, count = messages(f.read_bytes())
            print(f.name, "strings", len(out), "header count", count, "japanese", sum(bool(JP.search(s)) for s in out))


if __name__ == "__main__":
    main()
