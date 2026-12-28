"""Phase 3. Exercise the real writer with no translation and with a growing member."""
import gzip
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import arc
import build


def test_disc_identity(tmp_path):
    seen = set()

    def unchanged(path, data):
        assert path not in seen
        seen.add(path)
        return data

    out = tmp_path / "identity.iso"
    build.build_image(out, unchanged)
    assert len(seen) == 2675
    assert "ADD_DATA/FIRST.BIN/002_all_cmp_rls.bin/000_boss.rls" in seen
    assert "SCR/ALL_CMP_RLS.BIN.GZ/000_boss.rls" in seen
    with build.ROM.open("rb") as original, out.open("rb") as rebuilt:
        while True:
            offset = original.tell()
            a, b = original.read(1 << 20), rebuilt.read(1 << 20)
            if a != b:
                first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                pytest.fail(f"disc differs at {offset + first:#x}")
            if not a:
                break


def compressed(name, data):
    buf = io.BytesIO()
    with gzip.GzipFile(filename=f"{len(data)}_{name}", fileobj=buf, mode="wb", mtime=123) as f:
        f.write(data)
    return buf.getvalue()


@pytest.mark.parametrize("alignment", [16, 32, 64])
def test_growing_nested_member(alignment):
    old = arc.pack([compressed("a", b"old"), b"", compressed("b", b"keep")], alignment)
    source = compressed("archive", old)
    new = bytes(range(256)) * 5
    result = arc.repack(source, "top", lambda path, data: new if path == "top/000_a" else data)
    archive = gzip.decompress(result)
    assert arc.inflate(result)[1] == f"{len(archive)}_archive"
    (start, first), (hole, empty), (next_start, last), (end, marker) = arc.split(archive)
    assert start == alignment
    assert hole == next_start > arc.offsets(old)[2]
    assert end == len(archive)
    assert empty == marker == b""
    assert all(o % alignment == 0 for o in arc.offsets(archive))
    assert gzip.decompress(first) == new
    assert arc.inflate(first)[1] == f"{len(new)}_a"
    assert last == arc.split(old)[2][1]
    assert dict(arc.walk(result, "top")) == {"top/000_a": new, "top/002_b": b"keep"}
