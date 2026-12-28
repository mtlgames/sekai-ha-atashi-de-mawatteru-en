"""story_review.py: the story pass by the review agent for every chapter without a current verdict.

    python -X utf8 tools/story_review.py [--spec codex] [--jobs 4]

Run `batches.py chapters` and `qa_gate.py init` first. Reports go to work/qa/story/reports/, verdicts to
work/qa/story/verdicts/, Minor findings to docs/polish.md. A chapter with a Critical or Important finding gets `issue`."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def todo():
    out = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "todo",
                          str(STORY / "manifest.tsv"), str(STORY / "verdicts")],
                         cwd=ROOT, capture_output=True, encoding="utf-8", check=True).stdout
    return [line.split("\t")[0] for line in out.splitlines() if "\t" in line]


def review(name, spec):
    prompt = (f"Follow docs/story-reviewer-brief.md exactly. The chapter file is work/qa/story/chapters/{name}.txt. "
              "Read all of it, to its `## END` line, then reply with the report only.")
    report = STORY / "reports" / f"{name}.md"
    result = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec,
                             "--out", str(report)], cwd=ROOT, input=prompt, encoding="utf-8", errors="replace",
                            capture_output=True)
    if result.returncode:
        return name, result.stderr[-2000:]
    return name, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", default="codex")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    (STORY / "reports").mkdir(parents=True, exist_ok=True)
    names, failed = todo(), []
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, error in pool.map(lambda n: review(n, args.spec), names):
            if error:
                failed.append(name)
                print(f"FAILED {name}: {error}", flush=True)
                continue
            # one at a time: verdict appends to docs/polish.md
            subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "verdict",
                            str(STORY / "reports" / f"{name}.md"), str(STORY / "verdicts" / f"{name}.tsv"),
                            "--polish", str(ROOT / "docs/polish.md")], cwd=ROOT, check=True)
            print(f"done {name}", flush=True)
    print(f"{len(names) - len(failed)} of {len(names)} chapters reviewed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
