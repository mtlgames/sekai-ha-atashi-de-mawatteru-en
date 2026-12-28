"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit 1 on any failure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    [sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"],
    [sys.executable, "-X", "utf8", "tools/batches.py", "lint"],
]

if __name__ == "__main__":
    failed = [cmd for cmd in STEPS if subprocess.run(cmd, cwd=ROOT).returncode]
    for cmd in failed:
        print("FAILED:", " ".join(cmd[1:]))
    sys.exit(1 if failed else 0)
