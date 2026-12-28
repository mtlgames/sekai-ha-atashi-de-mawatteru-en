"""Shots of named scenes (scenes.py) on any build, several emulators at once.

    python -X utf8 tools/debug/shots.py ISO OUT SCENE[+CMD;CMD..] ...    # extra drive.py commands run after the scene

Each scene cold-boots and writes OUT/<scene>.png. Exit 1 if one fails."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drive  # noqa: E402
import scenes  # noqa: E402

WORKERS = 3  # six ran out of memory beside other jobs


def shoot(job):
    iso, out, spec = job
    name, _, extra = spec.partition("+")
    _, save, commands = scenes.SCENES[name]
    label = spec.translate(str.maketrans(" ;+", "___"))[:60] if extra else name
    folder = Path(out).resolve() / label
    game = drive.Game(folder, iso, save and drive.ROOT / "work/saves" / save / "ULJM054680000")
    try:
        for command in commands + [c for c in extra.split(";") if c]:
            game.command(command)
        game.shot("final")
    finally:
        game.close()
    (Path(out) / f"{label}.png").write_bytes((folder / "final.png").read_bytes())
    return f"{label}.png"


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    iso, out, *specs = sys.argv[1:]
    iso = str(Path(iso).resolve())
    failed = 0
    with ProcessPoolExecutor(WORKERS) as pool:
        jobs = {spec: pool.submit(shoot, (iso, out, spec)) for spec in specs}
        for spec, job in jobs.items():
            try:
                print(job.result())
            except Exception as error:
                failed = 1
                print(f"FAILED {spec}: {error!r}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
