"""Phase 1 check: the facts in docs/re/ hold on the dump. Rebuilds work/ if it is missing.

    python -X utf8 tools/recon_check.py
"""
import pathlib
import subprocess
import sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
ISO = ROOT / "rom/Sekai ha Atashi de Mawatteru.iso"


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


def main():
    run(TOOLS / "check_rom.py")
    if not (ROOT / "work/iso/PSP_GAME").is_dir():
        run(TOOLS / "iso9660.py", "x", ISO, "work/iso")
    if not (ROOT / "work/unpacked/SCR").is_dir():
        run(TOOLS / "arc.py", "x", "work/unpacked")
    if not (ROOT / "work/EBOOT.ELF").is_file():
        run(TOOLS / "decrypt_eboot.py")
    if not (ROOT / "work/gim/index.tsv").is_file():
        run(TOOLS / "skill.py", "gim.py", "scan", "work/unpacked", "--out", "work/gim")

    import dtbl
    import fontbin
    import rls

    scripts = rls.load_all()
    assert len(scripts) == 5, "script files"
    total = 0
    for name, s in scripts.items():
        assert s.build() == s.data, f"{name}: identity rebuild"
        total += len(list(s.strings()))

    tables = 0
    for f in (ROOT / "work/unpacked/TABLE/ALL_TBL.BIN.GZ").iterdir():
        if f.read_bytes()[:4] == b"DTBL":
            dtbl.records(f.read_bytes())
            tables += 1
    messages = 0
    for f in (ROOT / "work/unpacked/TABLE_SUB_JP/MESS_TBL.BIN.GZ").iterdir():
        out, count = dtbl.messages(f.read_bytes())
        assert len(out) == count, f"{f.name}: string count"
        messages += count

    font = fontbin.Font()
    assert all(font.glyph(chr(c)) for c in range(32, 127)), "font lacks ASCII"

    keys = {line.split("\t")[0] for line in (ROOT / "work/gim/index.tsv").read_text(encoding="utf-8").splitlines()}
    for key in ("103_0", "112_0", "220_0", "221_0", "1146_0", "097_6F4", "483_35D78", "1765_0", "1445_0",
                "1468_0", "2626_0"):
        assert key in keys, f"graphics.md names a missing GIM {key}"

    assert total and tables and messages
    print(f"recon ok: {total} script strings, {tables} record tables, {messages} table messages")


if __name__ == "__main__":
    main()
