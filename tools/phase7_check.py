"""phase7_check.py: phase 7 is done when this exits 0.
1. check.py (tests, batches.py lint: text, control codes, glossary, widths) and phase6_check.py (batch outputs,
   graphics rects, ending movie, a current story verdict for every chapter)
2. the English build, then verify_build.py: writes only where allowed, every graphic re-imported, no Japanese left
3. docs/polish.md has no open line
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [["tools/check.py"], ["tools/phase6_check.py"], ["tools/build.py"], ["tools/verify_build.py"]]

if __name__ == "__main__":
    for step in STEPS:
        print("==", " ".join(step), flush=True)
        if subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT).returncode:
            sys.exit(f"FAILED: {' '.join(step)}")
    if "- [ ]" in (ROOT / "docs/polish.md").read_text(encoding="utf-8"):
        sys.exit("FAILED: docs/polish.md has open lines")
    print("phase 7: OK")
