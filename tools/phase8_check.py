"""phase8_check.py: phase 8 is done when this exits 0. It reads what the tour left (tools/debug/tour.py, sheets.py).

1. the build is the shipped one: verify_build.py, and every scene of the tour ran on it without a failure
2. the emulator smoke test from a cold boot
3. every script row was drawn by some scene or is waived with a reason (docs/text_unshown.tsv)
4. no text runs into another or off the screen (overlap.py), centred texts are centred (docs/centred.tsv, inkbox.py)
5. every contact sheet has a current verdict "ok" or "fixed" (qa_gate.py), docs/polish.md has no open line
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISO = "build/sekai-atashi_en.iso"
SKILL = "tools/skill.py"


def run(*args):
    print("==", " ".join(args), flush=True)
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT)
    sys.stdout.buffer.write(b"\n".join(done.stdout.splitlines()[-6:]) + b"\n")
    sys.stdout.flush()
    return done.returncode


def tour_problems():
    """Scenes that failed, never ran, or ran on another build."""
    sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
    import tour_scenes
    from tour import ran_on, sha1
    image = sha1(ROOT / ISO)
    for name in tour_scenes.SCENES:
        if name not in tour_scenes.SCRATCH and (was := ran_on(ROOT / "work/qa/tour" / name)) != image:
            yield f"scene {name} " + ("ran on another build" if was else "failed or never ran")


def sheet_problems():
    """Sheets the manifest does not know, and scenes whose shots are newer than their sheets."""
    known = {Path(line.split("\t")[1]).name
             for line in (ROOT / "work/qa/manifest.tsv").read_text(encoding="utf-8").splitlines() if "\t" in line}
    sheets = {p.name: p.stat().st_mtime for p in (ROOT / "work/qa/sheets").glob("*.png")}
    for name in sorted(sheets.keys() - known):
        yield f"sheet {name} is not in the manifest (qa_gate.py init)"
    for done in (ROOT / "work/qa/tour").glob("*/done"):
        times = [at for name, at in sheets.items() if name.rsplit("_", 1)[0] == done.parent.name]
        if times and min(times) < done.stat().st_mtime:
            yield f"the sheets of {done.parent.name} are older than its last run (sheets.py)"


def centred_problems():
    """docs/centred.tsv: scene, shot (a glob), x,y,w,h inside the box, tolerance, extra options, what it is."""
    for line in (ROOT / "docs/centred.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        scene, shot, rect, tolerance, extra, what = line.split("\t")
        found = sorted((ROOT / "work/qa/tour" / scene).glob(shot + ".png"))
        if not found:
            yield f"{what}: no shot {scene}/{shot}"
        elif run(SKILL, "inkbox.py", str(found[0]), rect, "--tol", tolerance, *extra.split()):
            yield f"{what} is not centred in {found[0].name}"


def main():
    failed = [*tour_problems(), *sheet_problems(), *centred_problems()]
    for args in (("tools/verify_build.py",),
                 (SKILL, "emu.py", ISO, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"),
                 (SKILL, "textcover.py", "work/qa/tour", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"),
                 ("tools/debug/overlap.py",),
                 (SKILL, "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish",
                  "docs/polish.md")):
        if run(*args):
            failed.append(" ".join(args))
    if failed:
        sys.exit("FAILED:\n  " + "\n  ".join(failed))
    print("phase 8: OK")


if __name__ == "__main__":
    main()
