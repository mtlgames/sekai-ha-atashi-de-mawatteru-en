"""Write encoded text to each physical copy. Never put a plain ELF in an ISO."""
import struct
import tempfile
from pathlib import Path

import pyeboot

import dtbl
import extract
import rls


def messages(data, slots, edits):
    """Regenerate the offset vector, retaining the extra word and empty slots."""
    bounds = dtbl.message_offsets(data)
    out = bytearray(data[:bounds[0]])
    for i, slot in enumerate(slots):
        struct.pack_into("<I", out, i * 4, len(out))
        if slot.key in edits:
            out.extend(edits[slot.key] + bytes(2))
        else:
            out.extend(data[bounds[i]:bounds[i+1]])
    struct.pack_into("<I", out, bounds[0] - 8, len(out) - bounds[0] + 12)
    dtbl.message_offsets(out)
    return bytes(out)


def fixed(data, slots, edits):
    out = bytearray(data)
    for slot in slots:
        if slot.key not in edits:
            continue
        raw = edits[slot.key]
        step = 2 if slot.encoding == extract.WIDE else 1
        if (len(raw) % step or len(raw) + step > slot.size
                or any(raw[i:i+step] == bytes(step) for i in range(0, len(raw), step))):
            raise ValueError(f"{slot.key}: {len(raw)} + {step} bytes in {slot.size}")
        out[slot.offset:slot.offset+slot.size] = raw.ljust(slot.size, b"\0")
        if slot.key == "xmb_title":
            keys, _, count = struct.unpack_from("<III", data, 8)
            for i in range(count):
                entry = 20 + 16 * i
                key, = struct.unpack_from("<H", data, entry)
                if data.startswith(b"TITLE\0", keys + key):
                    struct.pack_into("<I", out, entry + 4, len(raw) + 1)
            list(extract.title(out))
    return bytes(out)


def sign(elf):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst, verify = (Path(tmp) / name for name in ("edit.elf", "EBOOT.BIN", "verify.elf"))
        src.write_bytes(elf)
        pyeboot.sign(str(src), str(dst), "1")
        signed = dst.read_bytes()
        pyeboot.decrypt(str(dst), str(verify))
        if not signed.startswith(b"~PSP") or verify.read_bytes() != elf:
            raise ValueError("signed EBOOT failed round trip")
        return signed


def rebuild(path, data, slots, edits):
    if path.startswith(extract.EVENT):
        script = rls.Script(data)
        offsets = {s.offset: edits[s.key] for s in slots if s.key in edits}
        body = script.build(offsets)
        rebuilt = rls.Script(body)
        if len(script.code) != len(rebuilt.code):
            raise ValueError(f"{path}: instruction count changed")
        return body
    if path.startswith(extract.MESSAGE):
        return messages(data, slots, edits)
    return fixed(data, slots, edits)
