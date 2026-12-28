"""Strings that run into each other or off the screen, found by tour.py while it runs (work/qa/tour/*/overlap.tsv).

    python -X utf8 tools/debug/overlap.py [--root work/qa/tour] [SCENE ...]

Compared are strings the game drew within 20 frames, so on one screen. Two on the same line (within 6 px) collide when
the ink of one passes the start of the next; a string is off the screen when its ink passes x 480 or starts before 0.
Exit 1 if anything is found that docs/overlap_ok.tsv does not allow: a pattern (* and ?) for the scene, text a and
text b (empty = a is off the screen), and the reason.
"""
import argparse
import fnmatch
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ALLOWED = ROOT / "docs/overlap_ok.tsv"


def collisions(rows):
    """[(text a, text b, pixels)] for rows of (x, y, align, width, text) drawn on one screen."""
    spans = []
    for x, y, align, width, text in rows:
        if text.strip() and "\n" not in text and (x or y):  # (0, 0): drawn into a texture that is placed later
            left = x - width / 2 if align & 1 else x - width if align & 2 else x
            spans.append((left, left + width, y, text))
    spans.sort()
    out = [(text, "", right - 480 if right > 482 else -left) for left, right, _, text in spans if right > 482 or left < -2]
    for i, (left, right, y, text) in enumerate(spans):
        for left2, right2, y2, text2 in spans[i + 1:]:
            if "\u3000\u3000" in text.strip():  # brackets with room for a number, which is drawn into the gap
                continue
            if abs(y - y2) < 6 and left2 < right - 2 and (left, y) != (left2, y2):
                out.append((text, text2, right - left2))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--root", type=Path, default=ROOT / "work/qa/tour")
    args = ap.parse_args()
    allowed = []
    if ALLOWED.exists():
        for line in ALLOWED.read_text(encoding="utf-8").splitlines()[1:]:
            *patterns, reason = line.split("\t")
            if reason.strip():
                allowed.append(patterns)
    found, missing = {}, []
    folders = [args.root / s for s in args.scenes] or sorted(p.parent for p in args.root.glob("*/text.tsv"))
    for folder in folders:
        if not (folder / "overlap.tsv").exists():
            missing.append(folder.name)
            continue
        for line in (folder / "overlap.tsv").read_text(encoding="utf-8").splitlines():
            shot, a, b, by = line.split("\t")
            if not any(all(map(fnmatch.fnmatchcase, (folder.name, a, b), patterns)) for patterns in allowed):
                found.setdefault((a, b), []).append((folder.name, shot, by))
    for (a, b), where in sorted(found.items(), key=lambda kv: -len(kv[1])):
        print(f"{len(where):4d}x by {where[0][2]} px  {a!r} -> {b!r}  {where[0][0]}/{where[0][1]}")
    if missing:
        print(f"no overlap.tsv, run them again: {' '.join(missing)}")
    print(f"{len(found)} collisions in {len(folders) - len(missing)} scenes")
    return 1 if found or missing else 0


if __name__ == "__main__":
    sys.exit(main())
