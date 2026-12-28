"""The game's archive format: a u32-LE offset table padded to 16 bytes, then members, many of them gzip.

`python tools/arc.py list FILE` prints members (recursing into nested archives);
`python tools/arc.py x OUTDIR` extracts every archive on the unpacked disc.
"""
import gzip
import pathlib
import struct
import sys
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
USRDIR = ROOT / "work/iso/PSP_GAME/USRDIR"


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
    """[(offset, raw member bytes)] of an archive."""
    offs = offsets(data)
    ends = offs[1:] + [len(data)]
    return [(o, data[o:e]) for o, e in zip(offs, ends)]


def inflate(raw):
    """(payload, name): gunzip a member (padding after the stream ignored), else raw and ''."""
    if raw[:3] != b"\x1f\x8b\x08":
        return raw, ""
    name = ""
    if raw[3] & 8:
        name = raw[10:raw.index(b"\0", 10)].decode("latin-1")
    d = zlib.decompressobj(31)
    return d.decompress(raw), name


def walk(data, path):
    """Yield (path, bytes) for every leaf file under data; members are path/NNN[_name]."""
    if data[:2] == b"\x1f\x8b":
        data, _ = inflate(data)
    if offsets(data) is None:
        yield path, data
        return
    for i, (_, raw) in enumerate(split(data)):
        if not raw:
            continue
        body, name = inflate(raw)
        name = name.split("_", 1)[1] if "_" in name else name
        yield from walk(body, f"{path}/{i:03}{'_' + name if name else ''}")


def disc_leaves():
    for f in sorted(USRDIR.rglob("*")):
        if f.is_file() and f.suffix.upper() not in (".AT3", ".PMF", ".PRX"):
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
