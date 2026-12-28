"""tour.py: the phase 8 QA tour. Every scene of tour_scenes.py from a cold boot, with shots and the text drawn.

    python -X utf8 tools/debug/tour.py [--iso ISO] [--jobs 3] [--force] [SCENE ...]

The English build goes to work/qa/tour/, the original (--iso rom/...) to work/qa/tour_jp/, one folder per scene:
    NN_<label>.png   the shots
    text.tsv         shot, x, y, alignment, width in px, text as drawn, script rows that hold it (English build)
    log.txt          "TEXT <hex>" per script row shown, for textcover.py; the numbers are those of build/strings.tsv
A scene whose folder is newer than the ISO is skipped (--force runs it again). Exit 1 if a scene fails.

Text is forced, not translated, for this: records are copied over the ones a screen shows, list lengths and flags are set
in the emulator's RAM. The disc image is the shipped one."""
import argparse
import hashlib
import pickle
import struct
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drive  # noqa: E402
import overlap  # noqa: E402
import textlog  # noqa: E402

import build  # noqa: E402
import dtbl  # noqa: E402
import extract  # noqa: E402

ROOT = drive.ROOT
STRINGS = ROOT / "build/strings.tsv"
SAVE_ID = "ULJM054680000"
RAM, RAM_SIZE = 0x08800000, 0x1800000
INVENTORY, SLOTS = 0x2E200, 104  # from *(VM_GLOBAL): s16 id, s16 -1; free slots -1, -1
PARTY, MEMBER = 0x3000C, 0x7C    # per character: name, stats, gear
MONEY = 0x30180
MESSAGES = 0x30724               # pointer to the message banks: one pointer per bank, each to string pointers
KIND = {"r006": 0, "r033": 1000, "r005": 2000}  # inventory id = kind + record


def out_dir(iso):
    return ROOT / "work/qa" / ("tour_jp" if Path(iso).resolve() == drive.ISO else "tour")


def numbers():
    """{row id: number} of every row with English; the "address" of a string in the coverage files."""
    import english
    return {key: n for n, key in enumerate(sorted(k for k, row in english.read_rows().items() if row["en"]), 1)}


class Tour:
    """One scene: a game session, its shots and the strings each one drew."""

    def __init__(self, name, iso, save, names):
        self.name, self.iso, self.names = name, iso, names
        self.out = out_dir(iso) / name
        if self.out.exists():
            for old in self.out.glob("*.png"):
                old.unlink()
        self.game = drive.Game(self.out, iso, save and drive.saves(iso) / save / SAVE_ID)
        self.english = self.game.english
        self.count, self.lines, self.shown, self.last, self.problems = 0, [], set(), [], []
        self.game.step(100)
        self.log = textlog.TextLog(self.game)
        self.banks, self.overlaps = {}, []

    # driving
    def do(self, *commands):
        for command in commands:
            word, _, rest = command.partition(" ")
            if word == "route" and self.game.f == 100:  # the first 100 frames are gone
                text = [s for s in Path(rest).read_text(encoding="utf-8").splitlines() if s and s[0] != "#"]
                frames, keys = text[0].split()
                for step in [f"{int(frames) - 100} {keys}", *text[1:]]:
                    self.game.command(step)
            else:
                self.game.command(command)

    def shot(self, label):
        """Save the screen, and the text drawn since the last shot."""
        name = f"{self.count:03d}_{label}"
        self.count += 1
        self.game.shot(name)
        self.last = self.log.take()
        looks, self.log.looks = self.log.looks, []
        if self.names:
            for look in looks:
                rows = [(r.x, r.y, r.align, self.names.width(r.text), self.names.plain(self.names.expand(r.text)))
                        for r in look]
                self.overlaps += ["\t".join((name, a, b, f"{by:.0f}")) for a, b, by in overlap.collisions(rows)]
        for row, ids in zip(self.last, self.names.spans(self.last) if self.names else [[]] * len(self.last)):
            text = self.names.plain(self.names.expand(row.text)) if self.names else row.text
            wide = self.names.width(row.text) if self.names else 0
            self.shown.update(ids)
            self.lines.append("\t".join((name, f"{row.x:g}", f"{row.y:g}", str(row.align), str(wide),
                                         text.replace("\n", "\\"), ",".join(ids))))
        return self.last

    def drawn(self):
        """Script rows in the last shot."""
        return {key for row in self.last for key in (self.names.ids(row.text) if self.names else ())}

    # memory
    @property
    def vm(self):
        return self.game.u32(drive.VM_GLOBAL)

    def poke(self, address, form, *values):
        self.game.write(address, struct.pack("<" + form, *values))

    def inventory(self, ids):
        """Fill the bag with these ids (KIND + record)."""
        ids = list(ids)[:SLOTS]
        cells = b"".join(struct.pack("<hh", i, -1) for i in ids)
        self.game.write(self.vm + INVENTORY, cells + b"\xff" * (4 * (SLOTS - len(ids))))

    def table(self, number):
        """RAM address of record table `number` (one copy, in the layout of the file)."""
        data = leaf(self.iso, f"{extract.RECORD}{number:03d}").rstrip(b"\0")
        ram = self.game.mem(RAM, RAM_SIZE)
        at = ram.find(data)
        if at < 0:
            raise ValueError(f"table {number} is not in RAM as built")
        return RAM + at

    def message(self, bank, slot, source):
        """Message `slot` of a bank shows message `source` from now on."""
        pointers = self.game.u32(self.game.u32(self.vm + MESSAGES) + 4 * bank)
        if pointers not in self.banks:  # the pointers as loaded: an earlier swap must not be a source
            self.banks[pointers] = self.game.mem(pointers, 4 * 112)
        self.game.write(pointers + 4 * slot, self.banks[pointers][4 * source:4 * source + 4])

    def close(self):
        self.game.close()

    def write(self, ids):
        (self.out / "text.tsv").write_text("".join(line + "\n" for line in self.lines), encoding="utf-8", newline="\n")
        (self.out / "overlap.tsv").write_text("".join(line + "\n" for line in self.overlaps), encoding="utf-8",
                                              newline="\n")
        (self.out / "log.txt").write_text("".join(f"TEXT {ids[key]:X}\n" for key in sorted(self.shown)),
                                          encoding="utf-8", newline="\n")


def record_text(iso, number, record):
    """The bytes of each text field of a record."""
    size, *fields = dtbl.FIELDS[number]
    data, start = leaf(iso, f"{extract.RECORD}{number:03d}"), 12 + record * size
    return [data[start + at:start + at + length] for at, length, _ in fields]


def distinct(iso, number):
    """The records of a table that have a text, one of each distinct text."""
    seen = {}
    for n in range(struct.unpack_from("<I", leaf(iso, f"{extract.RECORD}{number:03d}"), 8)[0]):
        text = tuple(record_text(iso, number, n))
        if any(t.strip(b"\0") for t in text):
            seen.setdefault(text, n)
    return list(seen.values())


class Records:
    """A record table in RAM whose shown records take the text of others."""

    def __init__(self, tour, number):
        self.tour, self.number, self.at = tour, number, tour.table(number)
        self.size, *self.fields = dtbl.FIELDS[number]

    def put(self, target, source):
        """Record `target` reads as `source`."""
        for (at, _, _), data in zip(self.fields, record_text(self.tour.iso, self.number, source)):
            self.tour.game.write(self.at + 12 + target * self.size + at, data)

    def name(self, target, data):
        """The first text field of record `target` holds these bytes (a name out of any table)."""
        at, length, _ = self.fields[0]
        data = data.rstrip(b"\0")
        data += b"\0" * (len(data) % 2)
        if len(data) > length - 2:
            raise ValueError(f"{len(data)} bytes do not fit the {length} of table {self.number}")
        self.tour.game.write(self.at + 12 + target * self.size + at, data.ljust(length, b"\0"))

    def filled(self):
        return distinct(self.tour.iso, self.number)


LEAVES = {}


def leaf(iso, path):
    iso = str(Path(iso).resolve())
    if iso not in LEAVES:
        LEAVES[iso] = {p: d for p, d in extract.leaves(Path(iso)) if p.startswith((extract.RECORD, extract.MESSAGE))}
    return LEAVES[iso][path]


def prepare(iso):
    """Read the disc images once, in a process of its own: that leaves 650 MB behind, too much for every worker."""
    leaf(iso, extract.RECORD + "000")
    slots = {slot.key: slot for _, _, found in extract.sources() for slot in found if slot.key[0] == "s"}
    names = textlog.Names(iso) if iso != drive.ISO else None
    out_dir(iso).mkdir(parents=True, exist_ok=True)
    # pickle is safe here: only this script writes the file, right before the workers read it
    data = pickle.dumps(({path: bytes(d) for path, d in LEAVES[str(iso)].items()}, names, slots))
    (out_dir(iso) / "data.pkl").write_bytes(data)


def sha1(iso):
    with open(iso, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def ran_on(folder):
    """SHA-1 of the image the scene last passed on, or None."""
    done = folder / "done"
    return done.read_text(encoding="utf-8").split("\n")[0] if done.exists() else None


def run(name, iso, image):
    """Run one scene. `image`: the SHA-1 of the iso, kept in the scene's file `done`."""
    import tour_scenes
    LEAVES[str(iso)], names, tour_scenes.SLOTS = pickle.loads((out_dir(iso) / "data.pkl").read_bytes())
    save, scene = tour_scenes.SCENES[name]
    start = time.time()
    tour = Tour(name, iso, save, names)
    try:
        scene(tour)
    finally:
        tour.close()
        tour.write(numbers() if names else {})
    if tour.problems:
        raise ValueError(f"{len(tour.problems)} problems\n" + "\n".join(tour.problems[:20]))
    (tour.out / "done").write_text(f"{image}\n{time.time() - start:.0f} s\n", encoding="utf-8")
    return f"{name}: {tour.count} shots, {len(tour.shown)} rows, {tour.game.f} frames, {time.time() - start:.0f} s"


def write_strings():
    STRINGS.write_text("".join(f"{key}\t{n:X}\n" for key, n in numbers().items()), encoding="utf-8", newline="\n")


def main():
    import tour_scenes
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--iso", type=Path, default=build.OUT)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    iso = args.iso.resolve()
    write_strings()
    todo, failed, image = [], [], sha1(iso)
    for name in args.scenes or [s for s in tour_scenes.SCENES if s not in tour_scenes.SCRATCH]:
        if args.force or args.scenes or ran_on(out_dir(iso) / name) != image:
            (out_dir(iso) / name / "done").unlink(missing_ok=True)
            todo.append(name)
    if todo:
        with ProcessPoolExecutor(1) as pool:
            pool.submit(prepare, iso).result()
    with ProcessPoolExecutor(args.jobs) as pool:
        jobs = {pool.submit(run, name, iso, image): name for name in todo}
        for job in as_completed(jobs):
            try:
                print(job.result(), flush=True)
            except Exception as error:
                failed.append(jobs[job])
                print(f"FAILED {jobs[job]}: {error!r}", flush=True)
                traceback.print_exception(error, limit=-4)
    print(f"{len(todo) - len(failed)} of {len(todo)} scenes done")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
