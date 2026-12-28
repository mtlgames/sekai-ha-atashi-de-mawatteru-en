import pathlib
import sys

import pytest

sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import rls  # noqa: E402

SCRIPTS = rls.load_all() if rls.RLS_DIR.is_dir() else {}
pytestmark = pytest.mark.skipif(not SCRIPTS, reason="work/unpacked absent (run tools/arc.py x work/unpacked)")


def shape(script):
    """The instruction stream with offsets named by the instruction they point at."""
    index = {c.off: i for i, c in enumerate(script.code)}
    return [(c.op, [(k, index[v] if k == rls.T else v) for k, v in c.args if k != rls.S])
            for c in script.code]


@pytest.mark.parametrize("name", sorted(SCRIPTS))
def test_identity_and_offsets(name):
    script = SCRIPTS[name]
    assert script.build() == script.data
    starts = {c.off for c in script.code}
    assert all(v in starts for c in script.code for k, v in c.args if k == rls.T)
    for _, _, _, text in script.strings():
        text.decode("cp932")


@pytest.mark.parametrize("name", sorted(SCRIPTS))
@pytest.mark.parametrize("extra", [1, 2, 3, 4, 61])
def test_lengthen_every_string(name, extra):
    script = SCRIPTS[name]
    new = {off: text + b"A" * extra for _, _, off, text in script.strings()}
    built = rls.Script(script.build(new))
    assert shape(built) == shape(script)
    assert [t for *_, t in built.strings()] == [new[off] for _, _, off, _ in script.strings()]


def test_unknown_string_offset():
    script = next(iter(SCRIPTS.values()))
    with pytest.raises(KeyError):
        script.build({1: b"x"})
