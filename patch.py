#!/usr/bin/env python3
"""DoDonPachi Dai-Ou-Jou Omake patcher.

    python patch.py               build roms/ddp3.zip -> work/dojomk.zip + .mra
    python patch.py --write-web   regenerate index.html data and the mister/ .mra

All patches are written against the DECRYPTED program. The cartridge cipher is an
XOR that depends only on the address, so  enc_new = enc_old ^ plain_old ^ plain_new
and neither patcher needs the cipher itself. The file is word-swapped (index ^ 1).
"""
import json
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path

BUILD = 1
DATE = "2026.12.04"     # set when a build is made; shown on boot screen and in .mra

# ---- tuning -------------------------------------------------------------
DRAIN = 3        # hit gauge drains this many times slower
STEP = 6         # empty gauge: lose 1 hit every STEP frames
HYPER_MULT = 3   # hyper gauge fills this many times faster

# ---- identity -----------------------------------------------------------
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "src" else HERE
MRA_NAME = "DoDonPachi Dai-Ou-Jou Omake.mra"
MRA_PATH = ROOT / "mister" / MRA_NAME
SOURCE_ZIP = "ddp3.zip"
OUT_ZIP = "dojomk.zip"
PROG_OUT = "omake.u36"
PROG_SRC = "ddpdoj/ddp3_v101.u36"

# (name in output zip, name in ddp3.zip, size, source CRC32)
FILES = [
    ("ddp3_bios.u37", "ddp3_bios.u37", 524288, "b3cc5c8f"),
    ("pgm_t01s.rom", "pgm_t01s.rom", 2097152, "1a7123a0"),
    ("pgm_m01s.rom", "pgm_m01s.rom", 2097152, "45ae7159"),
    (PROG_OUT, PROG_SRC, 2097152, "195b5c1e"),
    ("cave_t04401w064.u19", "cave_t04401w064.u19", 8388608, "3a95f19c"),
    ("cave_m04401b032.u17", "cave_m04401b032.u17", 4194304, "5a0dbd76"),
    ("cave_a04401w064.u7", "cave_a04401w064.u7", 8388608, "ed229794"),
    ("cave_a04402w064.u8", "cave_a04402w064.u8", 8388608, "752167b0"),
    ("cave_b04401w064.u1", "cave_b04401w064.u1", 8388608, "17731c9d"),
    ("ddp3_defaults.nv", "ddp3_defaults.nv", 131072, "571e96c0"),
]

BASE = 0x100000   # 68000 address of file offset 0


def H(text):
    return bytes.fromhex(text)


def L(value):
    return struct.pack(">I", value)


def W(value):
    return struct.pack(">H", value)


def make_patches():
    """Return [(68k address, old plaintext, new plaintext, description)]."""
    out = []

    def put(addr, old, new, what):
        assert len(old) == len(new), what
        out.append((addr, old, new, what))

    def blank(addr, new, what):
        put(addr, bytes(len(new)), new, what)

    def jsr(addr):
        return H("4eb9") + L(addr)

    # --- boot warning screen: 12 text lines + version footer ---------------
    old_lines = [
        "  THIS GAME IS FOR USE IN", "           JAPAN", "  ONLY. SALES, EXPORT, OR",
        "  OPERATION OUTSIDE THIS", "  COUNTRY MAY BE CONSTRUED", "  AS COPYRIGHT AND",
        "  TRADEMARK INFRINGEMENT.", "  VIOLATORS ARE SUBJECT TO", "  SEVERE PENALTIES AND",
        "  WILL BE PROSECUTED TO", "  THE FULL EXTENT OF THE", "  LAW.",
    ]
    new_lines = ["  " + s for s in (
        "THIS PROJECT IS", "UNOFFICIAL AND IS NOT", "AFFILIATED WITH,", "ENDORSED BY, OR",
        "AUTHORIZED BY CAVE. ALL", "RIGHTS TO THE ORIGINAL", "GAME AND ITS ASSOCIATED",
        "INTELLECTUAL PROPERTY", "REMAIN WITH THEIR", "RESPECTIVE RIGHTS", "HOLDERS.")] + [""]
    for n, (a, b) in enumerate(zip(old_lines, new_lines)):
        put(0x1599A2 + n * 0x20, a.ljust(28).encode(), b.ljust(28).encode(), f"boot text line {n + 1}")
    footer = f"{DATE}.BUILD {BUILD}"
    assert len(footer) <= 28
    put(0x159B22, b"    2002.04.05.MASTER VER   ", footer.center(28).encode(), "boot footer")

    # --- title screen: SALE BY AMI -> NOT FOR SALE (one sprite per letter) ---
    copyright_records = H(
        "0e000c00000006d80e000e80000006c00e001100000006c00e001380000006d8"
        "0e001780000007a40e001a000000078c0e001c80000008880e001f00000007bc"
        "0e002300000007a40e002580000008340e002780000006a80e00294000000690"
        "0e002b40000008100e002d80000008700e003000000007b00e003200000006a8")
    records = b"".join(
        struct.pack(">4H", 0x940, x * 64, 0, 0x78C + 12 * (ord(c) - 65))
        for c, x in zip("NOTFORSALE", [56, 66, 76, 92, 102, 112, 128, 138, 148, 158]))
    table = 0x12AC00
    blank(table, copyright_records + records + b"\xff" * 4, "title: relocated sprite table")
    put(0x15AC1E,
        H("49faff060c94ffffffff6700001c2214242c0004363c0208383c00024eb90013df5849ec000860dc4e75"),
        H("49f9") + L(table) +
        H("0c94ffffffff6700001a2214242c0004363c0208383c00024eb90013df58508c60de4e75"),
        "title: loop reads relocated table")

    # --- hit gauge: slow drain, count down when empty ----------------------
    def asm(items):
        pos, labels = 0, {}
        for it in items:
            if isinstance(it, bytes):
                pos += len(it)
            elif it[0] == "label":
                labels[it[1]] = pos
            else:
                pos += 2
        code = b""
        for it in items:
            if isinstance(it, bytes):
                code += it
            elif it[0] == "br":
                code += bytes([it[1], (labels[it[2]] - len(code) - 2) & 0xFF])
        return code

    cur = 0x12AE00

    def routine(items, what):
        nonlocal cur
        code = asm(items)
        addr = cur
        blank(addr, code, what)
        cur += len(code) + (len(code) & 1)
        return addr

    players = [
        dict(n=1, t=0x81B364, bar=0x81B36E, show=0x81B36C, cnt=0x81B37E, num=0x81B380, div=0x81B3F6,
             drain=0x182AA8, bardec=0x182A78, load=0x182A86, clr=0x1846E2, second=0x184742),
        dict(n=2, t=0x81B38E, bar=0x81B398, show=0x81B396, cnt=0x81B3A8, num=0x81B3AA, div=0x81B3F7,
             drain=0x182C46, bardec=0x182C16, load=0x182C24, clr=0x184892, second=0x1848F2),
    ]
    for p in players:
        t, div, n = L(p["t"]), L(p["div"]), p["n"]
        slow = routine([
            H("5239") + div, H("0c39") + W(DRAIN) + div, ("br", 0x65, "keep"),
            H("4239") + div, H("5379") + t, H("4e75"),
            ("label", "keep"), H("4a79") + t, H("4e75")], f"{n}P slow drain")
        bar = routine([H("33f9") + t + L(p["bar"]), H("4e75")], f"{n}P gauge follows timer")
        down = routine([
            H("3c39") + t, ("br", 0x66, "out"),
            H("4a79") + L(p["cnt"]), ("br", 0x67, "load"),
            H("5239") + div, H("0c39") + W(STEP) + div, ("br", 0x65, "load"),
            H("4239") + div,
            H("48e7e000"), H("7201"), H("7400"), H("3039") + L(p["cnt"]),
            H("023c00ef"), H("8101"), H("e058"), H("8102"), H("e058"),   # BCD - 1
            H("33c0") + L(p["cnt"]), H("33c0") + L(p["num"]),
            H("33fc00f0") + L(p["show"]),
            H("4a40"), ("br", 0x66, "pop"),
            H("33fc0001") + L(p["show"]),
            ("label", "pop"), H("4cdf0007"),
            ("label", "load"), H("3c39") + t,
            ("label", "out"), H("4e75")], f"{n}P count down")
        put(p["drain"], H("5379") + t, jsr(slow), f"{n}P hook drain")
        put(p["bardec"], H("5379") + L(p["bar"]), jsr(bar), f"{n}P hook gauge")
        put(p["load"], H("3c39") + t, jsr(down), f"{n}P hook count down")
        put(p["clr"], H("4279") + L(p["cnt"]), H("4e71") * 3, f"{n}P keep count on new chain")

    # second hit of a new chain: only force count = 1 if it is 0
    cur = 0x12AF40
    for p in players:
        cnt = L(p["cnt"])
        stub = routine([H("4a79") + cnt + H("6608") + H("33fc0001") + cnt + H("4e75")],
                       f"{p['n']}P resume chain")
        put(p["second"], H("33fc0001") + cnt, jsr(stub) + H("4e71"), f"{p['n']}P hook resume")

    # --- reset hit count on death ------------------------------------------
    def clear(*addrs):
        return b"".join(H("4279") + L(a) for a in addrs)

    p1 = clear(0x81B364, 0x81B36E, 0x81B36C, 0x81B37E, 0x81B380)
    p2 = clear(0x81B38E, 0x81B398, 0x81B396, 0x81B3A8, 0x81B3AA)
    death = (H("4a2e0017") + bytes([0x66, len(p1) + 2]) + p1 + bytes([0x60, len(p2)]) + p2 +
             H("206e000853504e75"))
    blank(0x12AF70, death, "death: clear chain")
    put(0x15EB46, H("206e00085350"), jsr(0x12AF70), "death: hook")

    # --- faster hyper gauge -------------------------------------------------
    cur = 0x12AFC0
    stubs = {}
    for meter, adds, lump in (
            (0x81B3EE, ((0x17E476, "d179"), (0x184A86, "d179"), (0x184B60, "d579"),
                        (0x184B8A, "d579"), (0x184BA0, "d579")), 0x185EEC),
            (0x81B3F0, ((0x17E3F0, "d179"), (0x184B28, "d179"), (0x184BE2, "d579"),
                        (0x184C0C, "d579"), (0x184C22, "d579")), 0x185F08)):
        for site, op in adds:
            old = H(op) + L(meter)               # add.w d0/d2,meter
            if old not in stubs:
                stubs[old] = routine([old * HYPER_MULT + H("4e75")], "hyper: repeated add")
            put(site, old, jsr(stubs[old]), "hyper: hook gain")
        put(lump, H("06790258") + L(meter), H("0679") + W(600 * HYPER_MULT) + L(meter),
            "hyper: fixed bonus")
    assert cur <= 0x12B100
    return out


def apply(program, patches):
    out = bytearray(program)
    for addr, old, new, _ in patches:
        for i, (a, b) in enumerate(zip(old, new)):
            out[(addr - BASE + i) ^ 1] ^= a ^ b
    return bytes(out)


def crc(data):
    return f"{zlib.crc32(data):08x}"


def read_sources():
    path = ROOT / "roms" / SOURCE_ZIP
    data = {}
    with zipfile.ZipFile(path) as z:
        for out, src, size, want in FILES:
            blob = z.read(src)
            if len(blob) != size or crc(blob) != want:
                sys.exit(f"{src}: wrong size or CRC")
            data[out] = blob
    return data


def write_zip(parts, path):
    """Stored zip with a fixed timestamp; byte-identical to index.html writeZip()."""
    time, date = (23 << 11) | (32 << 5), (16 << 9) | (12 << 5) | 24
    body, directory, offset = [], [], 0
    for name, data in parts:
        nm = name.encode()
        common = struct.pack("<5H3I2H", 20, 0, 0, time, date, zlib.crc32(data), len(data), len(data), len(nm), 0)
        body += [struct.pack("<I", 0x04034B50), common, nm, data]
        directory += [struct.pack("<IH", 0x02014B50, 20), common,
                      struct.pack("<3H2I", 0, 0, 0, 0x01800000, offset), nm]
        offset += 30 + len(nm) + len(data)
    dlen = sum(map(len, directory))
    end = struct.pack("<I4H2IH", 0x06054B50, 0, 0, len(parts), len(parts), dlen, offset, 0)
    path.write_bytes(b"".join(body + directory + [end]))


def mra_text(prog_crc):
    text = MRA_PATH.read_text(encoding="utf-8")
    text, a = re.subn(r"<name>.*?</name>",
                      f"<name>DoDonPachi Dai-Ou-Jou Omake ({DATE} Build {BUILD})</name>", text, count=1)
    text, b = re.subn(r'<part name="(?:ddp3_v101|omake)\.u36" crc="[0-9a-f]{8}"/>',
                      f'<part name="{PROG_OUT}" crc="{prog_crc}"/>', text)
    assert a == 1 and b == 1, "unexpected .mra layout"
    return text


def write_web(patches, prog_crc, mra):
    config = {"BUILD": BUILD, "DATE": DATE, "PROG": PROG_OUT, "PROGCRC": prog_crc, "OUT_ZIP": OUT_ZIP,
              "MRA_NAME": MRA_NAME, "FILES": FILES,
              "CODE": [[a - BASE, o.hex(), n.hex()] for a, o, n, _ in patches], "MRA": mra}
    page = ROOT / "index.html"
    text = page.read_text(encoding="utf-8")
    text, n = re.subn(r"(?m)^const C = .*$", lambda _: "const C = " + json.dumps(config) + ";", text)
    assert n == 1
    page.write_text(text, encoding="utf-8", newline="\n")
    MRA_PATH.write_text(mra, encoding="utf-8", newline="\n")


def main():
    patches = make_patches()
    data = read_sources()
    data[PROG_OUT] = apply(data[PROG_OUT], patches)
    prog_crc = crc(data[PROG_OUT])
    mra = mra_text(prog_crc)
    if "--write-web" in sys.argv:
        write_web(patches, prog_crc, mra)
        print("updated index.html and", MRA_NAME)
    out = ROOT / "work"
    out.mkdir(exist_ok=True)
    write_zip([(name, data[name]) for name, *_ in FILES], out / OUT_ZIP)
    (out / MRA_NAME).write_text(mra, encoding="utf-8", newline="\n")
    print(f"build {BUILD}: {PROG_OUT} crc {prog_crc} -> work/{OUT_ZIP}")


if __name__ == "__main__":
    main()
