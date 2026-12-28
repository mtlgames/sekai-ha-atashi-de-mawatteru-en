"""Script rows no scene of tour.py has drawn yet, by group, with their English.

    python -X utf8 tools/debug/unshown.py [PREFIX]

The gate itself is the skill's textcover.py with docs/text_unshown.tsv; this only says what is missing.
"""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import english  # noqa: E402


def missing():
    names = {}
    for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines():
        key, number = line.split("\t")[:2]
        names[int(number, 16)] = key
    seen = set()
    for log in (ROOT / "work/qa/tour").glob("*/log.txt"):
        seen |= {int(n, 16) for n in re.findall(r"TEXT ([0-9A-Fa-f]+)", log.read_text(encoding="utf-8"))}
    return [key for number, key in sorted(names.items()) if number not in seen]


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    rows = english.read_rows()
    gone = [key for key in missing() if key.startswith(prefix)]
    if prefix:
        for key in gone:
            print(key, repr(rows[key]["jp"][:40]), repr(rows[key]["en"][:60]), sep="\t")
    else:
        for group, count in sorted(collections.Counter(key.split("_")[0] for key in gone).items()):
            print(group, count)
    print(len(gone), "rows not drawn")


if __name__ == "__main__":
    main()
