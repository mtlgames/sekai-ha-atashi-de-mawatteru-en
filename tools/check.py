"""check.py: the repo's one-command check (the pre-commit hook runs it). Exit 1 on any failure.

Every test file and the text lint, each in its own process, four at a time."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON = [sys.executable, "-X", "utf8"]


def run(cmd):
    return subprocess.run(PYTHON + cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


if __name__ == "__main__":
    tests = sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "tests").glob("**/test_*.py"))
    steps = [["-m", "pytest", "-q", path] for path in tests] + [["tools/batches.py", "lint"]]
    failed = [] if tests else [["no tests found"]]
    with ThreadPoolExecutor(4) as pool:
        for cmd, done in zip(steps, pool.map(run, steps)):
            print("==", " ".join(cmd), flush=True)
            sys.stdout.buffer.write(done.stdout)
            if done.returncode:
                failed.append(cmd)
    for cmd in failed:
        print("FAILED:", " ".join(cmd))
    sys.exit(1 if failed else 0)
