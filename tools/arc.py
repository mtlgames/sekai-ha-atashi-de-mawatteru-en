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


# Z_BLOCK boundaries in the four pinned gzip streams around member 129 (ICON_TEX).
# Unpacked start, bit offset including the gzip header, unpacked end, aligned byte
# offset. The last 32 KiB before the end must be identical for later backreferences.
ROOM_BLOCKS = {
    "DUNGEON/ROOM_MDL.BIN.GZ": (3010786, 14884978, 3593174, 19412408 // 8),
    "DUNGEON/ROOM_MDL_CAS.BIN.GZ": (2947868, 12738095, 3332355, 15681752 // 8),
    "DUNGEON/ROOM_MDL_FIRE.BIN.GZ": (2952582, 13664580, 3438173, 17402032 // 8),
    "DUNGEON/ROOM_MDL_ICE.BIN.GZ": (2971264, 13730106, 3553327, 18257016 // 8),
}


def room_gzip(path, data, original, body):
    """Keep the models on the player's disc. Only recompress the blocks around the icon."""
    lo, bits, hi, suffix = ROOM_BLOCKS[path]
    if original[:lo] != body[:lo] or original[hi - 32768:] != body[hi - 32768:]:
        raise ValueError(f"{path}: edit outside icon blocks")
    # Use nonempty stored blocks at the joins. The game's decoder crashes on
    # zero-length stored blocks even though desktop zlib accepts them.
    byte, n = divmod(bits, 8)
    # Keep n bits, append the three zero header bits for a non-final stored block, align.
    bridge = (data[byte] & ((1 << n) - 1)).to_bytes((n + 3 + 7) // 8, "little")
    encoder = zlib.compressobj(9, wbits=-15)
    middle = encoder.compress(body[lo + 1:hi - 1]) + encoder.flush(zlib.Z_SYNC_FLUSH)
    if not middle.endswith(b"\0\0\xff\xff"):
        raise ValueError("missing sync marker")
    single = b"\x01\0\xfe\xff"
    packed = (data[:byte] + bridge + single + body[lo:lo + 1] + middle[:-4]
              + single + body[hi - 1:hi] + data[suffix:-8]
              + struct.pack("<II", zlib.crc32(body), len(body)))
    if _gunzip(packed)[0] != body:
        raise ValueError(f"{path}: gzip splice failed")
    return packed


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
        elif path in ROOM_BLOCKS:
            return room_gzip(path, data[:end], original, body)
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
        member = repack(raw, _member_path(path, i, raw), edit) if raw else b""
        if path in ROOM_BLOCKS and i == 129:
            member = member.ljust(len(raw), b"\0")  # preserve the offset table
        members.append(member)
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
