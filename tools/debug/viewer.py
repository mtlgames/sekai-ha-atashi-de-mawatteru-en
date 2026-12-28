"""viewer.py: show any event-script string in the game's own message box.

    python -X utf8 tools/debug/viewer.py OUT ID ... [--iso ISO]     # ID = <script>:<hex offset>, e.g. 004_world_map.rls:02098
    python -X utf8 tools/debug/viewer.py OUT --file IDS.txt          # one ID per line

Needs the world-map save (regen.py makes it). One cold boot shows every ID: each becomes a message (op 0x25) or
choice menu (op 0x26) instruction written over the start of the loaded script, then thread 0 is moved there.
Typing delays and waits (%T, %w) are dropped; layout codes stay. Writes OUT/<n>.png and OUT/shown.tsv (the text
the game's buffer held), which textcover.py can read."""
import argparse
import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))
import arc  # noqa: E402
import drive  # noqa: E402
import rls  # noqa: E402

ROOT = drive.ROOT
SAVE = "ULJM054680000"
CHOICE_BUFFER = 0x089BB818
SCRATCH = 0x100             # offset in the loaded script: map object code, already run when the map opened
TIMING = re.compile(rb"%[Tw]\d{3}")


def scripts():
    """{script file name: rls.Script} of the original game (the disc is unpacked on demand)."""
    if not rls.load_all():
        python = [sys.executable, "-X", "utf8"]
        if not arc.USRDIR.exists():
            subprocess.run(python + ["tools/iso9660.py", "x", str(drive.ISO), "work/iso"], cwd=ROOT, check=True)
        subprocess.run(python + ["tools/arc.py", "x", "work/unpacked"], cwd=ROOT, check=True)
    return rls.load_all()


def padded(text):
    return text + b"\0" * (4 - len(text) % 4)


def block(ins, texts, at, base, speed=b""):
    """The bytecode showing `ins` with `texts`, then a yield loop. speed: a %T code for the typing."""
    if ins.op == 0x25:
        code = struct.pack("<II", 0x25, ins.args[0][1]) + padded(speed + TIMING.sub(b"", texts[0]))
        loop = at + len(code)
    else:
        loop = at + 4 + sum(len(padded(t)) + 4 for t in texts)
        code = struct.pack("<I", 0x26)
        for t in texts:
            code += padded(t) + struct.pack("<I", loop - base if t else 0)
    return code + struct.pack("<III", 4, 5, loop - base)


class Viewer:
    """A session standing on a location message, from which any string can be shown."""

    def __init__(self, game):
        self.game = game
        game.route((ROOT / "tools" / "routes" / "load.txt").read_text(encoding="utf-8"))
        game.tap("circle", 20, 120)          # the "enter?" prompt -> the location message
        self.base = game.u32(drive.SCRIPT_BASES)
        self.at = self.base + SCRATCH
        self.choosing = False
        self.speed = b""

    def show(self, ins, texts, wait=None):
        """Show one instruction's strings; returns the text the game holds. wait: frames for the first page to be typed."""
        g = self.game
        if self.choosing:                    # a picked choice jumps into the block it came from: pick before writing
            g.tap("circle", 20, 40)
        self.choosing = ins.op == 0x26
        g.write(self.at, block(ins, texts, self.at, self.base, self.speed))
        g.write(g.thread() + 4, struct.pack("<I", self.at))
        g.tap("circle", 20, 20)              # dismiss what is open; the thread then runs the new block
        g.step(wait or 60 + 3 * len(texts[0]))
        if ins.op == 0x25:
            return g.message()
        return " | ".join(g.mem(CHOICE_BUFFER + i * 0x40, 0x40).decode("utf-16-le", "replace").split("\0")[0]
                          for i in range(3))


def lookup(all_scripts, ident):
    name, off = ident.split(":")
    off = int(off, 16)
    for ins, _, at, _ in all_scripts[name].strings():
        if at == off:
            return ins, [v[0] for k, v in ins.args if k == rls.S]
    raise SystemExit(f"no string at {ident}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--iso", default=drive.ISO)
    ap.add_argument("--sav", help="default: the world-map save this build made")
    args = ap.parse_args()
    ids = args.ids + (args.file.read_text(encoding="utf-8").split() if args.file else [])
    all_scripts = scripts()
    game = drive.Game(args.out, args.iso, args.sav or drive.saves(args.iso) / "world" / SAVE)
    try:
        viewer = Viewer(game)
        with open(game.out / "shown.tsv", "w", encoding="utf-8", newline="\n") as log:
            for n, ident in enumerate(ids):
                shown = viewer.show(*lookup(all_scripts, ident))
                game.shot(f"{n:05d}")
                log.write(f"{ident}\t{shown}\n")
    finally:
        game.close()


if __name__ == "__main__":
    main()
