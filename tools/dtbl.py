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
    ok = all(c == "\n" or " " <= c <= "~" or "\u2000" <= c <= "\u30ff" or "\u4e00" <= c <= "\u9fff"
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


def messages(data):
    """[str] of a message table, one per offset."""
    n = struct.unpack_from("<I", data)[0] // 4
    offs = struct.unpack_from(f"<{n}I", data)
    d = data.find(b"DTBL")
    count = struct.unpack_from("<I", data, d + 8)[0]
    out = []
    for o in offs:
        if not o:
            break
        end = o
        while data[end:end + 2] != b"\0\0":
            end += 2
        out.append(data[o:end].decode("utf-16le"))
    return out, count


def main():
    for f in sorted((UNPACKED / "TABLE/ALL_TBL.BIN.GZ").iterdir()):
        data = f.read_bytes()
        if data[:4] != b"DTBL":
            print(f.name, "not DTBL", len(data))
            continue
        recs = records(data)
        fields = text_fields(recs)
        sample = [text_at(recs[min(1, len(recs) - 1)], o) for o, _ in fields]
        print(f.name, "records", len(recs), "size", len(recs[0]), "fields", fields, sample[:3])
    for f in sorted((UNPACKED / "TABLE_SUB_JP").rglob("*")):
        if f.is_file():
            out, count = messages(f.read_bytes())
            print(f.name, "strings", len(out), "header count", count, "japanese", sum(bool(JP.search(s)) for s in out))


if __name__ == "__main__":
    main()
