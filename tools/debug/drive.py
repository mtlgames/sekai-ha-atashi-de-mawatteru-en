"""drive.py: a PPSSPPHeadless session for the debug tool and for exploring.

    python -X utf8 tools/debug/drive.py OUT ["cmd" ...] [--iso ISO] [--sav DIR]

A command is a route step "FRAMES KEYS" (psp.py's format), "shot NAME", "tap KEY" (20 frames down, 60 up),
"route FILE", "mash N [EN]" and "talk N [EN]" (N circle taps, EN on a translated build) or "warp HEX" (move the script thread to that file offset of the loaded
script; dismiss the open message afterwards). Without commands, they are read from stdin."""
import argparse
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import psp  # noqa: E402
import rls  # noqa: E402

ISO = ROOT / "rom" / "Sekai ha Atashi de Mawatteru.iso"

SCRIPT_BASES = 0x089BD998   # u32 load address per script slot; slot 0 is the running script
VM_GLOBAL = 0x088E4FF4      # pointer; the thread table is at +THREADS
THREADS = 0x305A8           # 0x64 bytes per thread: +0 flags (1 = active), +4 PC (RAM address)
MESSAGE = 0x089BB998        # UTF-16 copy of thread 0's current message


def saves(iso):
    """Where regen.py keeps the saves a build made itself: a save holds the default names and its own title."""
    return ROOT / "work" / ("saves" if Path(iso).resolve() == ISO else "saves_en")


class Game:
    def __init__(self, out, iso=ISO, sav=None):
        out = Path(out).resolve()
        ms = out / "memstick"
        psp.shutil.rmtree(ms, ignore_errors=True)
        if sav:
            psp.seed_saves(str(ms), str(sav))
        self.out, self.english = out, Path(iso).resolve() != ISO
        extra = os.environ.get("EMU_ARGS", "").split()  # e.g. "--log --memread=break --memwrite=break" for a crash
        self.run = psp.Run(psp.find_emu(None), str(iso), str(out), memstick=str(ms), **({"extra": extra} if extra else {}))
        self.run.ws.s.settimeout(600)
        self.f = 0

    def step(self, frames, keys=()):
        self.run.press(set(keys))
        self.f += frames
        self.run.run_to(self.f)

    def tap(self, key, hold=20, wait=60):
        self.step(hold, [key])
        self.step(wait)

    def route(self, text):
        for n, keys in psp.parse_route(text):
            self.step(n, keys)
        self.run.press(set())

    def mem(self, addr, size):
        return self.run.ws.mem(addr, size)

    def u32(self, addr):
        return struct.unpack("<I", self.mem(addr, 4))[0]

    def write(self, addr, data):
        self.run.ws.call("memory.write", address=addr, base64=psp.base64.b64encode(data).decode())

    def shot(self, name):
        return self.run.shot(name if name.endswith(".png") else name + ".png")

    def thread(self, i=0):
        return self.u32(VM_GLOBAL) + THREADS + i * 0x64

    def warp(self, offset):
        """Point thread 0 at `offset` of the loaded script, given as the offset in the original file: a translated
        script has the same instructions at other offsets. It runs once the open message is dismissed."""
        base = self.u32(SCRIPT_BASES)
        data = self.mem(base, self.u32(base + 32))  # header word 8 is the file size, rounded up to 16
        for tail in (0, 4, 8, 12):
            try:
                code = rls.Script(data[:len(data) - tail]).code
                break
            except (ValueError, struct.error):
                if tail == 12:
                    raise
        for script in rls.load_all().values():
            if [i.op for i in script.code] == [i.op for i in code[:len(script.code)]]:
                index = next((n for n, i in enumerate(script.code) if i.off == offset), None)
                if index is None:
                    raise ValueError(f"no instruction at {offset:#x}")
                break
        else:
            raise ValueError("the loaded script matches no original")
        self.write(self.thread() + 4, struct.pack("<I", base + code[index].off))

    def message(self):
        return self.mem(MESSAGE, 0x1000).decode("utf-16-le", "replace").split("\0")[0]

    def close(self):
        self.run.close()

    def command(self, line):
        word, _, rest = line.strip().partition(" ")
        if word == "shot":
            self.shot(rest)
        elif word == "tap":                  # "tap KEY [HOLD WAIT]"
            key, *times = rest.split()
            self.tap(key, *map(int, times))
        elif word == "warp":
            self.warp(int(rest, 16))
        elif word in ("mash", "talk"):       # "talk N [EN]": N slower taps; the English pages are not the original's
            counts = rest.split()
            for _ in range(int(counts[-1 if self.english else 0])):
                self.tap("circle", 20, 40 if word == "mash" else 60)
        elif word == "route":
            self.route(Path(rest).read_text(encoding="utf-8"))
        elif word:
            self.route(line)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("commands", nargs="*")
    ap.add_argument("--iso", default=ISO)
    ap.add_argument("--sav")
    args = ap.parse_args()
    game = Game(args.out, args.iso, args.sav)
    try:
        for line in args.commands or sys.stdin.read().splitlines():
            game.command(line)
        game.shot("final")
    finally:
        game.close()


if __name__ == "__main__":
    main()
