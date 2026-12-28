"""regen.py: reach every scene of scenes.py from a cold boot and prove it (phase 2's check).

    python -X utf8 tools/debug/regen.py [--iso ISO] [--only NAME,..] [--jobs 2] [--record]

No user save and no playthrough: stage 0 starts a new game and saves, stage 1 makes the field save from it.
A scene passes when its last screen matches its signature in proofs.tsv (a 16x9 grey thumbnail, so it survives
text changes but not a different screen). Then the string viewer shows four strings and each must be in the
game's message buffer. Exit 1 on any failure. --record rewrites the signatures: look at work/qa/scenes/sheet.png
before committing them."""
import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.append(str(ROOT / "tools"))
import drive  # noqa: E402
from scenes import KEEP, SCENES  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import sheet  # noqa: E402

ISO = ROOT / "rom" / "Sekai ha Atashi de Mawatteru.iso"
OUT = ROOT / "work" / "qa" / "scenes"  # a translated build: scenes_en
PROOFS = HERE / "proofs.tsv"
SAVE_ID = "ULJM054680000"
TOLERANCE = 10          # mean grey difference per thumbnail cell
VIEWER_IDS = ["004_world_map.rls:02098", "000_boss.rls:00e44", "002_local_map.rls:0c3a8", "004_world_map.rls:0827c"]
VIEWER_TEXT = ["ノーブル・キャピタル", "へっへへへ", "剣を持つ魔物", "こうしてアンジェラ"]
W, H = 16, 9


def signature(png):
    """W x H grey thumbnail of a screenshot."""
    width, height, bpp, rows = sheet.read_png(str(png))
    out = bytearray()
    for cy in range(H):
        for cx in range(W):
            total = n = 0
            for y in range(cy * height // H, (cy + 1) * height // H, 3):
                for x in range(cx * width // W, (cx + 1) * width // W, 3):
                    p = rows[y][x * bpp:x * bpp + 3]
                    total += sum(p) // len(p)
                    n += 1
            out.append(total // n)
    return bytes(out)


def distance(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def run(name, iso):
    """Run one scene; returns an error string or None."""
    _, save, commands = SCENES[name]
    out = OUT / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [sys.executable, "-X", "utf8", str(HERE / "drive.py"), str(out), "--iso", str(iso)]
    if save:
        cmd += ["--sav", str(drive.saves(iso) / save / SAVE_ID)]
    with open(out / "run.log", "w", encoding="utf-8") as log:
        code = subprocess.run(cmd, input="\n".join(commands), text=True, encoding="utf-8", cwd=ROOT,
                              stdout=log, stderr=log, timeout=900).returncode
    if code:
        return f"exit {code}, see {out / 'run.log'}"
    if name in KEEP:
        made = out / "memstick" / "PSP" / "SAVEDATA" / SAVE_ID
        if not (made / "DATA.BIN").exists():
            return "the game wrote no save"
        shutil.copytree(made, drive.saves(iso) / KEEP[name] / SAVE_ID, dirs_exist_ok=True)


def view(iso):
    out = OUT / "viewer"
    cmd = [sys.executable, "-X", "utf8", str(HERE / "viewer.py"), str(out), *VIEWER_IDS, "--iso", str(iso)]
    code = subprocess.run(cmd, cwd=ROOT, timeout=900).returncode
    if code:
        return f"viewer exit {code}"
    if Path(iso).resolve() != ISO:
        return None          # a translated build shows other text; the marker build checks ids
    shown = (out / "shown.tsv").read_text(encoding="utf-8").splitlines()
    missing = [t for t, line in zip(VIEWER_TEXT, shown) if t not in line]
    if len(shown) != len(VIEWER_IDS) or missing:
        return f"viewer did not show {missing or 'every id'}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", type=Path, default=ISO)
    ap.add_argument("--only", help="comma-separated scene names (their saves must already exist)")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--record", action="store_true")
    args = ap.parse_args()
    if args.iso.resolve() != ISO:
        global OUT
        OUT = OUT.with_name("scenes_en")
    names =args.only.split(",") if args.only else list(SCENES)
    proofs = {}
    if PROOFS.exists():
        for line in PROOFS.read_text(encoding="utf-8").splitlines():
            name, sig = line.split("\t")
            proofs[name] = bytes.fromhex(sig)
    failed, shots = {}, []
    for stage in sorted({SCENES[n][0] for n in names}):
        batch = [n for n in names if SCENES[n][0] == stage]
        with ThreadPoolExecutor(args.jobs) as pool:
            for name, error in zip(batch, pool.map(lambda n: run(n, args.iso), batch)):
                if not error:
                    sig = signature(OUT / name / "final.png")
                    shots.append(OUT / name / "final.png")
                    if args.record:
                        proofs[name] = sig
                    elif name not in proofs:
                        error = "no recorded proof"
                    elif distance(sig, proofs[name]) > TOLERANCE:
                        error = f"wrong screen (difference {distance(sig, proofs[name]):.1f}), see {OUT / name}"
                if error:
                    failed[name] = error
                print(f"{'FAIL' if error else 'ok  '} {name} {error or ''}", flush=True)
    if not args.only:
        error = view(args.iso)
        if error:
            failed["viewer"] = error
        print(f"{'FAIL' if error else 'ok  '} viewer {error or ''}")
    if args.record:
        PROOFS.write_text("".join(f"{n}\t{s.hex()}\n" for n, s in proofs.items() if n in SCENES), encoding="utf-8",
                          newline="\n")
    if shots:
        label = [sys.executable, str(Path(SKILL) / "scripts" / "sheet.py"), *map(str, shots), "--cols", "4",
                 "--max", "40", "--out", str(OUT / "sheet.png")]
        subprocess.run(label, check=True, stdout=subprocess.DEVNULL)
    print(f"{len(names) - len(set(failed) - {'viewer'})}/{len(names)} scenes reached, {len(failed)} failures")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
