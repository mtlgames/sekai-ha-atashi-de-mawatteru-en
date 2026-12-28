"""phase7_check.py: phase 7 is done when this exits 0.
1. side by side: check.py (tests, batches.py lint: text, control codes, glossary, widths) and phase6_check.py (batch
   outputs, graphics rects, ending movie, a current story verdict for every chapter)
2. the English build, then verify_build.py: writes only where allowed, every graphic re-imported, no Japanese left
3. docs/polish.md has no open line
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = [["tools/check.py", "tools/phase6_check.py"], ["tools/build.py"], ["tools/verify_build.py"]]


def run(script):
    return subprocess.run([sys.executable, "-X", "utf8", script], cwd=ROOT, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT)


if __name__ == "__main__":
    for stage in STAGES:
        with ThreadPoolExecutor() as pool:
            results = list(zip(stage, pool.map(run, stage)))
        for script, done in results:
            print("==", script, flush=True)
            sys.stdout.buffer.write(done.stdout)
            sys.stdout.flush()
        if failed := [script for script, done in results if done.returncode]:
            sys.exit(f"FAILED: {', '.join(failed)}")
    if "- [ ]" in (ROOT / "docs/polish.md").read_text(encoding="utf-8"):
        sys.exit("FAILED: docs/polish.md has open lines")
    print("phase 7: OK")
