"""phase6_check.py: phase 6 is done when this exits 0.
1. batches.py lint: every row has English (or a reason in script/keep_jp.txt), codes, glossary and widths are right;
   batches.py sync: so does every batch output, regenerated from the script
2. gfx.py check: every image of the survey is redrawn, only inside its rects, in every copy
3. gfx_movie.py: the ending movie with English credits is built from the current texts (cached) and passes pmf.problems
4. the story manifest holds the current text of every chapter, and each has a current ok/fixed verdict
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = "work/qa/story"
STEPS = [
    ["tools/batches.py", "lint"],
    ["tools/batches.py", "sync"],
    ["tools/gfx.py", "check"],
    ["tools/gfx_movie.py"],
    ["tools/batches.py", "chapters"],
    ["tools/skill.py", "qa_gate.py", "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt"],
    ["tools/skill.py", "qa_gate.py", "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"],
]

if __name__ == "__main__":
    for step in STEPS:
        print("==", " ".join(step), flush=True)
        if subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT).returncode:
            sys.exit(f"FAILED: {' '.join(step)}")
    print("phase 6: OK")
