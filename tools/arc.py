"""The game's archive format: aligned u32-LE offset tables and members, many of them gzip.

`python tools/arc.py list FILE` prints members (recursing into nested archives);
`python tools/arc.py x OUTDIR` extracts every archive on the unpacked disc.
"""
import math
import pathlib
import struct
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
USRDIR = ROOT / "work/iso/PSP_GAME/USRDIR"
MEDIA_SUFFIXES = (".AT3", ".PMF", ".PRX")
GZIP = b"\x1f\x8b\x08"


def offsets(data):
    """Member offsets, or None if data is not an archive."""
    if len(data) < 32:
        return None
    first = struct.unpack_from("<I", data)[0]
    if first < 16 or first > min(len(data), 0x10000) or first % 16:
        return None
    offs = []
    for i in range(first // 4):
        v = struct.unpack_from("<I", data, i * 4)[0]
        if v == 0:
            break
        if v % 16 or v > len(data) or (offs and v < offs[-1]):
            return None
        offs.append(v)
    if any(data[len(offs) * 4:first]):
        return None
    return offs


def split(data):
    """[(offset, raw member bytes)] including the empty end marker."""
    offs = offsets(data)
    ends = offs[1:] + [len(data)]
    return [(o, data[o:e]) for o, e in zip(offs, ends)]


def pack(members, alignment):
    """Write member offsets, a final end offset and zero-aligned payloads."""
    size = 4 * (len(members) + 1)
    out = bytearray(size + (-size % alignment))
    for i, raw in enumerate(members):
        struct.pack_into("<I", out, i * 4, len(out))
        out.extend(raw)
        out.extend(bytes(-len(out) % alignment))
    struct.pack_into("<I", out, len(members) * 4, len(out))
    return bytes(out)


def _gunzip(raw):
    stream = zlib.decompressobj(31)
    body = stream.decompress(raw)
    if not stream.eof or any(stream.unused_data):
        raise ValueError("truncated gzip or nonzero data after stream")
    return body, len(raw) - len(stream.unused_data)


def _gzip_name(raw):
    if raw.startswith(GZIP) and raw[3] & 8:
        return raw[10:raw.index(b"\0", 10)].decode("latin-1")
    return ""


def inflate(raw):
    """(payload, name): gunzip a member with zero padding, else raw and ''."""
    if not raw.startswith(GZIP):
        return raw, ""
    return _gunzip(raw)[0], _gzip_name(raw)


def _member_path(path, i, raw):
    name = _gzip_name(raw).split("_", 1)[-1]
    return f"{path}/{i:03}{'_' + name if name else ''}"


def repack(data, path, edit):
    """Unpack recursively, apply edit(path, bytes) at each walk() leaf, then rebuild."""
    if data.startswith(GZIP):
        original, end = _gunzip(data)
        body = repack(original, path, edit)
        # All streams on this disc have just FNAME, with a decimal size prefix.
        start = data.index(b"\0", 10) + 1
        size, name = data[10:start].split(b"_", 1)
        if data[3] != 8 or int(size) != len(original):
            raise ValueError(f"{path}: unexpected gzip header")
        header = data[:10] + str(len(body)).encode("ascii") + b"_" + name
        if body == original:
            # zlib doesn't reproduce the original encoder's block boundaries.
            compressed = data[start:end - 8]
        else:
            encoder = zlib.compressobj(9, wbits=-15)
            compressed = encoder.compress(body) + encoder.flush()
        return header + compressed + struct.pack("<II", zlib.crc32(body), len(body))

    offs = offsets(data)
    if offs is None:
        return edit(path, data)
    if offs[-1] != len(data):
        raise ValueError(f"{path}: missing end offset")
    # Infer the largest common power-of-two alignment (16, 32 or 64 here).
    common = math.gcd(*offs)
    alignment = common & -common
    members = []
    for i, (start, end) in enumerate(zip(offs, offs[1:])):
        raw = data[start:end]
        members.append(repack(raw, _member_path(path, i, raw), edit) if raw else b"")
    return pack(members, alignment)


def walk(data, path):
    """Yield (path, bytes) for every leaf file under data; members are path/NNN[_name]."""
    if data.startswith(GZIP):
        data, _ = inflate(data)
    if offsets(data) is None:
        yield path, data
        return
    for i, (_, raw) in enumerate(split(data)):
        if not raw:
            continue
        yield from walk(raw, _member_path(path, i, raw))


def disc_leaves():
    for f in sorted(USRDIR.rglob("*")):
        if f.is_file() and f.suffix.upper() not in MEDIA_SUFFIXES:
            yield from walk(f.read_bytes(), f.relative_to(USRDIR).as_posix())


def main():
    if sys.argv[1] == "list":
        p = pathlib.Path(sys.argv[2])
        for path, body in walk(p.read_bytes(), p.name):
            print(len(body), body[:12].hex(), path)
    else:
        out = pathlib.Path(sys.argv[2])
        for path, body in disc_leaves():
            dst = out / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(body)


if __name__ == "__main__":
    main()
