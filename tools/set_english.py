"""Set the English of script rows without touching their other columns.

    python -X utf8 tools/set_english.py CHANGES.txt

CHANGES.txt: one "id<TAB>new English" per line. Prints old and new; stops before writing if an id is unknown, a value
holds a tab, or a file would change its number of columns. Then run `tools/batches.py sync`.
"""
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "script"


def main():
    changes = {}
    for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
        if line.strip():
            key, text = line.split("\t")
            changes[key] = text
    out = {}
    for file in sorted(SCRIPT.glob("*.tsv")):
        data = file.read_bytes().decode("utf-8")
        newline = "\r\n" if "\r\n" in data else "\n"
        lines = data.split(newline)
        head = lines[0].split("\t")
        if "en" not in head or "id" not in head:
            continue
        at, en = head.index("id"), head.index("en")
        for n, line in enumerate(lines):
            cells = line.split("\t")
            if n and len(cells) == len(head) and cells[at] in changes:
                new = changes.pop(cells[at])
                print(f"{cells[at]}: {cells[en]!r} -> {new!r}")
                cells[en] = new
                lines[n] = "\t".join(cells)
                out[file] = newline.join(lines)
    if changes:
        sys.exit(f"unknown ids: {', '.join(changes)}")
    for file, data in out.items():
        file.write_bytes(data.encode("utf-8"))
    print(f"{len(out)} files written")


if __name__ == "__main__":
    main()
