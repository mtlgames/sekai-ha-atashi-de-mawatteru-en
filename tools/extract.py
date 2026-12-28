"""Extract the supported disc to new TSVs. See docs/re/extraction.md for the schema."""
import argparse
import csv
import re
import struct
import tempfile
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pyeboot

import arc
import build
import check_rom
import dtbl
import iso9660
import rls
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
EVENT = "SCR/ALL_CMP_RLS.BIN.GZ/"
RECORD = "TABLE/ALL_TBL.BIN.GZ/"
MESSAGE = "TABLE_SUB_JP/MESS_TBL.BIN.GZ/"
FIRST = "ADD_DATA/FIRST.BIN/"
COPIES = {EVENT: FIRST + "002_all_cmp_rls.bin/", RECORD: FIRST + "000_all_tbl.bin/",
          MESSAGE: FIRST + "001_mess_tbl.bin/"}
PROG = ("BATTLE", "COM", "COM_LMAP", "DUNGEON", "SAVE_LOAD", "SHOP", "SMAIN", "ZCOM", "LOADING", "TITLE")
ELF = "SYSDIR/EBOOT.ELF"
SFO = "PARAM.SFO"
WIDE = "utf-16le"
SJIS = "cp932"
UTF8 = "utf-8"
HEADER = ("id", "offset", "bytes", "speaker", "jp", "en", "box")
DATA_HEADER = ("id", "offset", "bytes", "value", "reason")


def leaves(iso=None):
    """Read from the dump, including system text. No dependency on work/ or the built ISO.
    With `iso`, the same leaves of a built image (tools/verify_build.py)."""
    if iso is None:
        check_rom.check()
    with open(iso or build.ROM, "rb") as disc:
        for path, lba, size, _ in iso9660.listing(disc):
            disc.seek(lba * 2048)
            if path.startswith("/PSP_GAME/USRDIR/") and not path.endswith(arc.MEDIA_SUFFIXES):
                yield from arc.walk(disc.read(size), path.removeprefix("/PSP_GAME/USRDIR/"))
            elif path == "/PSP_GAME/PARAM.SFO":
                yield SFO, disc.read(size)
            elif path == "/PSP_GAME/SYSDIR/EBOOT.BIN":
                with tempfile.TemporaryDirectory() as tmp:
                    src, out = Path(tmp) / "EBOOT.BIN", Path(tmp) / "EBOOT.ELF"
                    src.write_bytes(disc.read(size))
                    pyeboot.decrypt(str(src), str(out))
                    elf = out.read_bytes()
                if not elf.startswith(b"\x7fELF"):
                    raise ValueError("unexpected EBOOT")
                yield ELF, elf


@cache
def codec(encoding):
    return Table.load(ROOT / "tbl" / (encoding + ".tbl"))


@dataclass(frozen=True)
class Slot:
    key: str
    offset: int
    size: int
    encoding: str
    box: str
    reason: str = ""

    def raw(self, data):
        """Payload only. Step over whole code units, including ASCII in UTF-16."""
        step = 2 if self.encoding == WIDE else 1
        block = data[self.offset:self.offset + self.size]
        for i in range(0, len(block), step):
            if block[i:i+step] == bytes(step):
                return block[:i]
        raise ValueError(f"{self.key}: no terminator inside slot")

    def row(self, data):
        raw = self.raw(data)
        table = codec(self.encoding)
        text, used = table.decode(raw, length=len(raw))
        if used != len(raw) or table.encode(text) != raw:
            raise ValueError(f"{self.key}: codec roundtrip failed")
        prefix = (self.key, f"{self.offset:06X}", str(self.size))
        if self.reason or not text:
            return "data", (*prefix, text, self.reason or "empty")
        speaker = re.search(r"%n(.*?)%X0108", text) if self.box == "dialogue" else None
        group = self.key.split("_")[0] if self.key[0] in "smr" else "system"
        return group, (*prefix, speaker[1] if speaker else "", text, "", self.box)


def events(name, data):
    script = rls.Script(data)
    for ins, _, off, raw in script.strings():
        size = (len(raw) + 4) & ~3  # NUL, then align to the next word
        box = "choice" if ins.op == 0x26 else "dialogue"
        yield Slot(f"s{name[:3]}_{off:05X}", off, size, SJIS, box)


def records(number, data):
    if number in dtbl.BINARY:
        return
    stride, *fields = dtbl.FIELDS[number]
    recs = dtbl.records(data)
    if len(recs[0]) != stride:
        raise ValueError(f"unexpected stride in table {number}")
    for i, rec in enumerate(recs):
        for start, size, field in fields:
            off = 12 + stride * i + start
            key = f"r{number:03}_{i:03}_{start:03}"
            reason = "zero placeholder" if rec[start:start+4] == b"0\0\0\0" else ""
            yield Slot(key, off, size, WIDE, f"r{number:03}_{field}", reason)


def messages(number, data):
    bounds = dtbl.message_offsets(data)
    for i, (start, end) in enumerate(zip(bounds, bounds[1:])):
        grid = number == 42 and 16 <= i <= 20
        yield Slot(f"m{number:03}_{i:03}", start, end - start, WIDE,
                   PROG[number - 36].lower(), "name-entry grid" if grid else "")


def system(elf):
    # File offsets, including short joining strings and punctuation.
    for box, offsets in (
        ("default_name", (0xE1064, 0xE1070, 0xE2E10, 0xE2E1C, 0xE2FEC, 0xE2FF8)),
        ("fragment", (0xE57D8, 0xE57DC, 0xE5884, 0xE5894, 0xE77B0)),
        ("save", (0xE7530, 0xE754C, 0xE755C, 0xE759C, 0xE75C8, 0xE7674)),
    ):
        for off in offsets:
            end = (elf.index(0, off) + 4) & ~3
            yield Slot(f"e{off:06X}", off, end - off, SJIS, box)
    # Window setup strings contain controls only. Exclude the two conversion maps.
    for match in re.finditer(rb"(?:\\\0)?%\0(?:[ -~]\0)+\0\0", elf):
        off = match.start()
        if not 0xA0E60 <= off < 0xE0E60:
            yield Slot(f"e{off:06X}", off, len(match[0]), WIDE, "", "layout controls")


def title(sfo):
    keys, values, count = struct.unpack_from("<III", sfo, 8)
    for i in range(count):
        key, fmt, length, cap, pos = struct.unpack_from("<HHIII", sfo, 20 + 16 * i)
        if sfo.startswith(b"TITLE\0", keys + key):
            off = values + pos
            if fmt != 0x204 or sfo.index(0, off) + 1 != off + length or length > cap:
                raise ValueError("invalid TITLE")
            yield Slot("xmb_title", off, cap, UTF8, "xmb")
            return
    raise ValueError("missing TITLE")


def sources(files=None):
    """One logical source for all physical copies. The same offsets work on each."""
    if files is None:
        files = leaves()
    for path, data in files:
        for prefix, other in COPIES.items():
            if path.startswith(prefix):
                name = path[len(prefix):]
                paths = (path, other + name)
                if prefix == EVENT:
                    slots = events(name, data)
                elif prefix == RECORD:
                    slots = records(int(name), data)
                else:
                    paths += (f"TABLE_SUB_JP/PROG_MESS_{PROG[int(name)-36]}.TBL",)
                    slots = messages(int(name), data)
                yield paths, data, list(slots)
        if path == ELF:
            yield (path,), data, list(system(data))
        elif path == SFO:
            yield (path,), data, list(title(data))


def documents(files=None):
    docs = {}
    for paths, data, slots in sources(files):
        for slot in slots:
            group, row = slot.row(data)
            docs.setdefault(group, [DATA_HEADER if group == "data" else HEADER]).append(row)
    return docs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "work/extracted")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    docs = documents()
    if any((out / f"{name}.tsv").exists() for name in docs):
        parser.error("destination TSVs already exist, choose a fresh --out to protect translations")
    for name, rows in docs.items():
        with (out / f"{name}.tsv").open("x", encoding="utf-8", newline="") as f:
            csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, lineterminator="\n").writerows(rows)
    print(f"{sum(len(rows)-1 for rows in docs.values())} slots in {len(docs)} TSVs")


if __name__ == "__main__":
    main()
