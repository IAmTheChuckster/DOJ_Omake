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

BUILD = 15
DATE = "2026.12.05"     # set when a build is made; shown on boot screen and in .mra

# ---- tuning -------------------------------------------------------------
DRAIN = 3        # hit gauge drains this many times slower
STEP = 6         # empty gauge: lose 1 hit every STEP frames
HYPER_MULT = 3   # hyper gauge fills this many times faster
ENEMY_R = 24     # destroyed enemy cancels bullets within this many pixels
CHAIN_R = 10     # each cancelled bullet cancels others within this many pixels
STAR = 0x20      # item type the game's own cancel spawns
SHOT_PAD = 4    # pixels added around a hyper shot's own hit size
SHOT_METER = 8   # hyper gauge gained per shot-cancelled bullet (full = 2399)
VOLLEY_SPEED = 8    # in hyper each shot is tripled; speed step between copies
HIT_HI = (0x81F900, 0x81F902)   # fifth digit of each hit counter
STREAM_PERIOD = 8   # frames between repeats in hyper (4, 8, 16 or 32)
STREAM_SLOTS = 48   # remembered bullet spawns
STREAM_RAM = 0x81F000   # unused work RAM for the repeat table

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
    return struct.pack(">H", value & 0xFFFF)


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
            H("4a79") + L(p["cnt"]), ("br", 0x66, "go"),
            H("4a79") + L(HIT_HI[n - 1]), ("br", 0x67, "load"),
            ("label", "go"),
            H("5239") + div, H("0c39") + W(STEP) + div, ("br", 0x65, "load"),
            H("4239") + div,
            H("48e7e000"), H("7201"), H("7400"), H("3039") + L(p["cnt"]),
            H("023c00ef"), H("8101"), H("e058"), H("8102"), H("e058"),   # BCD - 1
            H("33c0") + L(p["cnt"]), H("33c0") + L(p["num"]),
            H("33fc00f0") + L(p["show"]),
            H("4a40"), ("br", 0x66, "pop"),
            H("4a79") + L(HIT_HI[n - 1]), ("br", 0x66, "pop"),
            H("33fc0001") + L(p["show"]),
            ("label", "pop"), H("4cdf0007"),
            ("label", "load"), H("3c39") + t,
            ("label", "out"), H("4e75")], f"{n}P count down")
        put(p["drain"], H("5379") + t, jsr(slow), f"{n}P hook drain")
        put(p["bardec"], H("5379") + L(p["bar"]), jsr(bar), f"{n}P hook gauge")
        put(p["load"], H("3c39") + t, jsr(down), f"{n}P hook count down")
        put(p["clr"], H("4279") + L(p["cnt"]), H("4e71") * 3, f"{n}P keep count on new chain")

    # second hit of a new chain: only force count = 1 if it is 0
    cur = 0x12D600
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

    # --- boss fights: drop the hyper item instead of auto-stocking it -------
    # --- boss fights: hyper items behave as they do elsewhere ---------------
    # outside a hyper, drop the item instead of stocking it
    for n, site in ((1, 0x1859FE), (2, 0x185A9E)):
        put(site, H("6710"), H("6010"), f"{n}P hyper item drops during bosses")
    # the hypers held during a hyper are released when it ends, but not while the
    # boss flag is set; release them there too
    for n, site in ((1, 0x18590C), (2, 0x18596E)):
        put(site, H("671a"), H("601a"), f"{n}P held hypers drop during bosses")

    # --- hyper: rapid-fire shots cancel bullets -----------------------------
    cur = 0x1304B0
    cancels = []
    for p, shots, flag, best, meter, full in (
            (players[0], 0x8104E6, 0x81B3E2, 0x81B3D6, 0x81B3EE, 0x1859D4),
            (players[1], 0x810BA6, 0x81B3E4, 0x81B3D8, 0x81B3F0, 0x185A74)):
        cnt = L(p["cnt"])
        # +1 hit (BCD), keep the chain alive, add to the hyper gauge
        award = routine([
            H("7201 7400 3039") + cnt + H("023c00ef c101 e058 c102 e058"),
            H("33c0") + cnt, H("33c0") + L(p["num"]),
            H("b079") + L(best), ("br", 0x63, "kept"), H("33c0") + L(best),
            ("label", "kept"),
            H("33f9") + L(0x81B356) + L(p["t"]), H("33f9") + L(0x81B356) + L(p["bar"]),
            H("33fc00f0") + L(p["show"]),
            H("0679") + W(SHOT_METER) + L(meter), jsr(full), H("4e75")],
            f"{p['n']}P shot cancel reward")

        code, labels, fixups = bytearray(), {}, []

        def op(h):
            code.extend(H(h))

        def br(opcode, name):          # 16-bit displacement branch
            op(opcode)
            fixups.append((len(code), name))
            code.extend(bytes(2))

        code.extend(H("4a79") + L(flag))           # only while in hyper
        br("6700", "done")
        op("48e7fffe")
        code.extend(H("4df9") + L(0x817D30))       # a6 = enemy bullets
        op("3e3c00d1")
        labels["bullet"] = len(code)
        op("4a16")
        br("6a00", "next")
        code.extend(H("4bf9") + L(shots))          # a5 = this player's shots
        op("7c23")
        labels["shot"] = len(code)
        op("4a15")
        br("6a00", "miss")
        # the box is the shot's own size: +$12 along the screen, +$14 across
        for off, size in (("0002", "0012"), ("0004", "0014")):
            op("302e" + off + "906d" + off + "322d" + size)
            code.extend(H("0641") + W(SHOT_PAD * 64))
            op("d041d241b041")
            br("6200", "miss")
        op("48e70306")                             # save d6-d7/a5-a6
        code.extend(H("70") + bytes([STAR]) + jsr(0x17E1BE))
        op("4cdf60c0")
        op("42563d7cffff0002")                     # remove bullet
        op("48e70306")
        code.extend(jsr(award))
        op("4cdf60c0")
        br("6000", "next")
        labels["miss"] = len(code)
        op("4bed0030")
        br("51ce", "shot")
        labels["next"] = len(code)
        op("4dee0040")
        br("51cf", "bullet")
        op("4cdf7fff")
        labels["done"] = len(code)
        code.extend(H("4e75"))
        for at, name in fixups:
            code[at:at + 2] = W(labels[name] - at)
        entry = cur
        blank(entry, bytes(code), f"{p['n']}P hyper shot cancel")
        cur += len(code)
        cancels.append(entry)

    # Run both from the shot update loop. The combo routine used before is
    # skipped in boss fights.
    blank(cur, jsr(cancels[0]) + jsr(cancels[1]) + jsr(0x130800) + jsr(0x12D280) + H("4df9") + L(0x8104E6) + H("4e75"),
          "hyper shot cancel dispatch")
    put(0x152C7A, H("4df9") + L(0x8104E6), jsr(cur), "shot loop hook")

    # --- hyper: enemies repeat their last volley without pause --------------
    # Slot: +0 shooter, +4 frame, +6 shooter word 0, +8 d0-d6/a4-a5
    # (d2 holds the offset from the shooter), +$2C which spawn routine.
    code, labels, fixups = bytearray(), {}, []

    def op(h):
        code.extend(H(h.replace(" ", "")))

    def br(opcode, name):
        op(opcode)
        fixups.append((len(code), name))
        code.extend(bytes(2))

    def label(name):
        labels[name] = len(code)

    def at(opcode, addr):
        op(opcode)
        code.extend(L(addr))

    SPAWNS = (0x17FD16, 0x17FFBE)
    FRAME, FLAG, TABLE = STREAM_RAM, STREAM_RAM + 2, STREAM_RAM + 0x10
    SIZE, LAST = 0x2E, STREAM_SLOTS - 1
    base = 0x130800

    # once per frame
    label("tick")
    at("4a79", 0x81B3E2); br("6600", "on")
    at("4a79", 0x81B3E4); br("6600", "on")
    at("4279", FLAG)
    op("2f08 2f07")                                # push a0, d7
    at("41f9", TABLE)
    op("3e3c"); code.extend(W(LAST))
    label("wipe")
    op("4290 41e8"); code.extend(W(SIZE))
    br("51cf", "wipe")
    op("2e1f 205f 4e75")
    label("on")
    op("48e7 fffe")
    at("5279", FRAME)
    at("33fc 0001", FLAG)
    at("47f9", TABLE)
    op("3e3c"); code.extend(W(LAST))
    label("slot")
    op("2013"); br("6700", "next")                 # empty
    op("2c40 3016 b06b 0006"); br("6600", "drop")  # shooter gone
    op("4a6e 0018"); br("6b00", "drop")            # shooter destroyed
    at("3039", FRAME)
    op("906b 0004 0240"); code.extend(W(STREAM_PERIOD - 1))
    br("6600", "next")
    op("48e7 0110")                                # save d7/a3
    op("4ceb 307f 0008")                           # d0-d6/a4-a5
    op("4842 d46e 0002 4842 d46e 0004")            # d2 += shooter position
    op("4a6b 002c"); br("6600", "second")
    code.extend(jsr(SPAWNS[0])); br("6000", "fired")
    label("second")
    code.extend(jsr(SPAWNS[1]))
    label("fired")
    op("4cdf 0880")
    label("next")
    op("47eb"); code.extend(W(SIZE))
    br("51cf", "slot")
    at("4279", FLAG)
    op("4cdf 7fff 4e75")
    label("drop")
    op("4293"); br("6000", "next")

    # remember a shot: a6 = shooter, a0 free for use, type in d7 slot
    for kind, entry in enumerate(SPAWNS):
        label(f"hook{kind}")
        at("4a79", 0x81B3E2); br("6600", f"active{kind}")
        at("4a79", 0x81B3E4); br("6700", f"orig{kind}")
        label(f"active{kind}")
        at("4a79", FLAG); br("6600", f"triple{kind}")  # our own repeat
        # extra bullets the spawn routine makes for itself are not remembered
        at("0c97", 0x17FEB0); br("6500", f"rec{kind}")
        at("0c97", 0x17FF48); br("6300", f"triple{kind}")
        label(f"rec{kind}")
        op("48e7 0380")                            # save d6-d7/a0
        at("bdfc", 0x810000); br("6500", f"out{kind}")
        at("bdfc", 0x817D30); br("6400", f"out{kind}")
        at("3c39", FRAME)
        at("41f9", TABLE)
        op("3e3c"); code.extend(W(LAST))
        label(f"old{kind}")                        # forget its earlier volley
        op("bdd0"); br("6600", f"keep{kind}")
        op("bc68 0004"); br("6700", f"keep{kind}")
        op("4290")
        label(f"keep{kind}")
        op("41e8"); code.extend(W(SIZE))
        br("51cf", f"old{kind}")
        at("41f9", TABLE)
        op("3e3c"); code.extend(W(LAST))
        label(f"free{kind}")
        op("4a90"); br("6700", f"take{kind}")
        op("41e8"); code.extend(W(SIZE))
        br("51cf", f"free{kind}")
        br("6000", f"out{kind}")                   # table full
        label(f"take{kind}")
        op("208e 3146 0004 3156 0006")
        op("317c"); code.extend(W(kind)); op("002c")
        op("4cd7 00c0")                            # original d6-d7
        op("48e8 307f 0008")
        op("3e2e 0002 9f68 0010 3e2e 0004 9f68 0012")
        label(f"out{kind}")
        op("4cdf 01c0")
        # in hyper, two extra copies first, each at a higher speed
        label(f"triple{kind}")
        op("48e7 fffe")
        at("0680", VOLLEY_SPEED << 16)             # speed = high word of d0
        br("6100", f"orig{kind}")
        op("4cd7 7fff")
        at("0680", (2 * VOLLEY_SPEED) << 16)
        br("6100", f"orig{kind}")
        op("4cdf 7fff")
        label(f"orig{kind}")
        code.extend(H("48e701c03e3900813034") + H("4ef9") + L(entry + 10))

    for where, name in fixups:
        code[where:where + 2] = W(labels[name] - where)
    assert base + len(code) <= 0x130C6D
    blank(base, bytes(code), "hyper: repeat enemy volleys")
    for kind, entry in enumerate(SPAWNS):
        put(entry, H("48e701c03e3900813034"),
            H("4ef9") + L(base + labels[f"hook{kind}"]) + H("4e71") * 2,
            "hyper: hook bullet spawn")

    # --- stage tally: item counts up to 9999, full bonus ---------------------
    for a in (0x17E29C, 0x17E6CA, 0x17E78E, 0x17E84E, 0x17E936, 0x17EA1E, 0x17EAFA,
              0x17EC12, 0x17ED2E, 0x17EE4A, 0x17EF66, 0x17F07E, 0x17F19A, 0x17F2B6):
        put(a, H("0c5003e8"), H("0c502710"), "item count limit test")
        put(a + 6, H("30bc03e7"), H("30bc270f"), "item count limit 9999")
    # the tally counts in 16 bits, so one unit is now worth ten old ones
    for a, old, value in ((0x18BEC8, 10, 1), (0x18BEE2, 20, 2),
                          (0x18BF1A, 10, 1), (0x18BF34, 20, 2)):
        put(a, H("cafc") + W(old), H("cafc") + W(value), "tally bonus units")

    cur = 0x130B00

    def stub(code, what):
        nonlocal cur
        at = cur
        blank(at, code, what)
        cur += len(code)
        return at

    step = stub(H("203c00000100" "3e3c0001" "4e75"), "tally: award one new unit")
    for a, field in ((0x18BF9C, "001a"), (0x18BFD8, "001e"),
                     (0x18C048, "0024"), (0x18C084, "0028")):
        put(a, H("5b6e" + field), H("536e" + field), "tally: count down by one")
        put(a + 4, H("70503e3c0001"), jsr(step), "tally: award per step")
    # button held down: award everything left at once
    for a, first, second, back in ((0x18BF88, "001a", "001e", H("604a")),
                                   (0x18C034, "0024", "0028", H("604a"))):
        skip = stub(H("e188" "426e" + first + "426e" + second + "3e3c0001" "4e75"),
                    "tally: award the rest")
        put(a, H("e988" "426e" + first + "426e" + second) + back,
            jsr(skip) + H("6052" "4e71" "4e71"), "tally: skip the count")

    draw = jsr(0x13DE72)
    zero = stub(draw + H("04410200") + draw + H("4e75"), "tally: extra zero")
    for a in (0x18C57C, 0x18C690, 0x18C7C8, 0x18C8DC):
        put(a, draw, jsr(zero), "tally: bonus gets one more zero")
    tail = (H("3407" "0242000f" "d442" "d442" "24312000" "04410200") + draw)
    digit = stub(draw + H("e84f" "67") + bytes([len(tail)]) + tail + H("4e75"),
                 "tally: fourth count digit")
    for a in (0x18C546, 0x18C65A, 0x18C792, 0x18C8A6):
        put(a, draw, jsr(digit), "tally: draw four count digits")
    assert cur <= 0x130C6D

    # --- hit counter: a fifth digit, up to 99999 -----------------------------
    cur = 0x12D280
    watch = []
    for i, (cnt, timer) in enumerate(((0x81B37E, 0x81B364), (0x81B3A8, 0x81B38E))):
        hi, prev = L(HIT_HI[i]), L(HIT_HI[i] + 8)
        c, t = L(cnt), L(timer)
        watch.append([
            H("3039") + c, H("3239") + prev, H("33c0") + prev,
            H("0c419000"), ("br", 0x65, "notup"), H("0c401000"), ("br", 0x64, "notup"),
            H("4a40"), ("br", 0x66, "up"), H("4a79") + t, ("br", 0x67, "reset"),
            ("label", "up"), H("0c790009") + hi, ("br", 0x65, "inc"),
            H("33fc9999") + c, H("33fc9999") + prev, ("br", 0x60, "done"),
            ("label", "inc"), H("5279") + hi, ("br", 0x60, "done"),
            ("label", "notup"), H("0c409000"), ("br", 0x65, "nodown"),
            H("0c411000"), ("br", 0x64, "nodown"),
            H("4a79") + hi, ("br", 0x67, "done"), H("5379") + hi, ("br", 0x60, "done"),
            ("label", "nodown"), H("4a40"), ("br", 0x66, "done"),
            H("4a79") + t, ("br", 0x66, "done"), H("0c410001"), ("br", 0x63, "done"),
            ("label", "reset"), H("4279") + hi,
            ("label", "done"), H("4e75")])
    one = routine(watch[0], "1P fifth hit digit")
    two = routine(watch[1], "2P fifth hit digit")
    assert one == 0x12D280
    # the dispatcher calls the first address, so run both from a small entry
    entry = routine([H("48e7c000"), jsr(one), jsr(two), H("4cdf0003"), H("4e75")],
                    "fifth digit entry")
    out[:] = [(a, o, n.replace(jsr(0x12D280), jsr(entry)) if w == "hyper shot cancel dispatch" else n, w)
              for a, o, n, w in out]

    # on-screen counter: 1P moves right to make room, 2P has room on the left
    for i, (site, row, shift) in enumerate(((0x182A7E, 7, True), (0x182C1C, 8, False))):
        hi, d4 = L(HIT_HI[i]), H("383c") + W(row)
        digit = [H("48417200") if False else H("4841323c4fc04841"), H("363c0610"),
                 H("2a3c001c9778"), H("4a7900803902"), ("br", 0x66, "font"),
                 H("2a3c001c9980"), ("label", "font"),
                 d4, H("7400"), H("3439") + hi, H("d442"),
                 H("41f900183aee"), H("34302000"), H("d485"), H("4ef90013fa68")]
        move = [H("06410480")] if shift else []
        left = [] if shift else [H("04410480")]
        draw = routine([d4, H("4a79") + hi, ("br", 0x66, "big"), H("4ef900183a28"),
                        ("label", "big"), H("48e7c000")] + move +
                       [H("008680000000"), jsr(0x183A28), H("4cdf0003")] + left + digit,
                       f"{i + 1}P draw fifth digit")
        old = d4 + H("6100") + W(0x183A28 - (site + 6))
        put(site, old, jsr(draw) + H("4e71"), f"{i + 1}P counter draw hook")

    # --- bee score: hit count x 1000 with the full five-digit count ---------
    # d5 holds the low four digits; the fifth is passed in a scratch word.
    # The original treats counts from 8000 up as negative and pays x1.
    SCRATCH = L(0x81F910)
    for i, (site, cnt) in enumerate(((0x17E410, 0x81B37E), (0x17E38A, 0x81B3A8))):
        grab = routine([H("33f9") + L(HIT_HI[i]) + SCRATCH, H("3a39") + L(cnt), H("4e75")],
                       f"{i + 1}P bee count")
        put(site, H("3a39") + L(cnt), jsr(grab), f"{i + 1}P bee count hook")
    cur = 0x12D4A0

    def jmp(addr):
        return H("4ef9") + L(addr)

    score = routine([
        H("426e0020"),                                    # no fifth digit yet
        H("4a44"), ("br", 0x67, "one"),
        H("3439") + SCRATCH,
        H("08390001") + L(0x813058), ("br", 0x67, "have"), H("7400"),
        ("label", "have"), H("4a42"), ("br", 0x66, "big"),
        H("4a45"), ("br", 0x67, "one"),
        H("3d45001e"), jmp(0x17E4D6),
        ("label", "big"),
        H("3d45001e"), H("3d420020"), H("002e005a0020"),  # tag 5A0n
        H("2f00"), H("e188e188"), H("1216"), H("5342"),   # value x 10000
        ("label", "add"), H("48e7e000"), jsr(0x184596), H("4cdf0007"),
        H("51ca") + W(-16),
        H("201f"), jmp(0x17E4D6),
        ("label", "one"), jmp(0x17E4F6)], "bee: full count score")
    put(0x17E4C8, H("4a44672a" "4a456726" "6b24" "3d45001e"),
        jmp(score) + H("4e71") * 4, "bee: score hook")
    popup = routine([
        H("302e001e"), H("7c00"),
        H("342e0020"), H("0c2a005a") if False else H("e04a"), H("0c02005a"), ("br", 0x66, "out"),
        H("48e7d000"),
        H("342e0020"), H("024200ff"), H("c4fc0024"), H("068200000000") if False else H("0682001e7ffc"),
        H("0641fe00"), H("383c001d"), jsr(0x13EBF2),
        H("4cdf000b"),
        H("06410200"), H("7c01"),
        ("label", "out"), H("4e75")], "bee: fifth pop-up digit")
    put(0x17FA8A, H("302e001e7c00"), jsr(popup), "bee: pop-up hook")
    assert cur <= 0x12D600

    # --- hidden bees appear uncovered as soon as they are on screen ---------
    # skip the wait for the laser: go straight to the uncover path (no score)
    for site, uncover in ((0x174FF4, 0x17508E), (0x175178, 0x1751B0)):
        put(site, H("1b7c00010016"), H("4ef9") + L(uncover), "bees start uncovered")

    # --- chain bullet cancel on enemy destruction ---------------------------
    CODE = 0x12B100
    code, labels, fixups = bytearray(), {}, []


    def op(h):
        code.extend(H(h.replace(' ', '')))


    def br(opcode, name):          # 16-bit displacement branch
        op(opcode)
        fixups.append((len(code), name))
        code.extend(b'\0\0')


    def label(name):
        labels[name] = len(code)


    op('0801 0004'); br('6700', 'done')            # only real kills (d1 bit 4)
    op('4a6e 0018'); br('6a00', 'done')            # enemy health must be < 0
    op('48e7 fffe')
    op('302e 0002 322e 0004 3f00 3f01')            # push enemy position
    op('7a01')                                     # d5 = positions waiting
    code.extend(H('2c3c') + L(ENEMY_R ** 2))       # d6 = radius squared
    label('next_pos')
    op('381f 361f 5345')                           # pop position (d3, d4)
    code.extend(H('4df9') + L(0x817D30))
    op('3e3c 00d1')
    label('scan')
    op('4a16'); br('6a00', 'skip')                 # bullet not live
    op('302e 0002 9043 ec40')                      # dx in pixels
    op('322e 0004 9244 ec41')                      # dy in pixels
    for reg in ('3400', '3401'):                   # quick box test
        op(reg)
        code.extend(H('0642') + W(ENEMY_R) + H('0c42') + W(2 * ENEMY_R))
        br('6200', 'skip')
    op('c1c0 c3c1 d081 b086'); br('6200', 'skip')  # dx^2 + dy^2 > r^2
    op('3f2e 0002 3f2e 0004 5245')                 # queue this bullet's position
    op('48e7 1f02')
    code.extend(H('70') + bytes([STAR]) + H('4eb9') + L(0x17E1BE))
    op('4cdf 40f8')
    op('4256 3d7c ffff 0002')                      # remove bullet
    label('skip')
    op('4dee 0040'); br('51cf', 'scan')
    code.extend(H('2c3c') + L(CHAIN_R ** 2))
    op('4a45'); br('6600', 'next_pos')
    op('4cdf 7fff')
    label('done')
    code.extend(H('3439') + L(0x812FFC) + H('4e75'))
    for at, name in fixups:
        code[at:at + 2] = W(labels[name] - at)
    blank(CODE, bytes(code), "bullet cancel routine")
    put(0x1845CC, H("3439") + L(0x812FFC), jsr(CODE), "bullet cancel: hook scoring")
    # --- extend every 10,000,000, at most 5 lives in stock ------------------
    # score thresholds are BCD score / 10; bit 31 of a step means "repeat"
    for n, (first, step) in enumerate(((0x01000000, 0x02000000), (0x05000000, 0x05000000),
                                       (0x00500000, 0x01500000))):
        put(0x186750 + n * 4, L(first), L(0x01000000), "extend: first score")
        put(0x186760 + n * 4, L(step), L(0x81000000), "extend: repeat step")
    # stock limit 20 -> 5; the next threshold advances even when full
    put(0x1827BC, H("0c530014" "671e" "5253" "61002b66"),
        H("61002b6e" "0c530005" "641a" "5253"), "extend: stock limit")
    for a, field in ((0x152A12, 0x813022), (0x152A58, 0x813024),
                     (0x15236A, 0x813022), (0x152382, 0x813024)):
        put(a, H("0c790014") + L(field), H("0c790005") + L(field), "life stock limit 5")
    # title screen and service menu text
    texts = (("1ST 10000000PTS", "2ND 30000000PTS"), ("1ST  50000000PTS", "2ND 100000000PTS"),
             ("1ST  5000000PTS", "2ND 20000000PTS"))
    for n, pair in enumerate(texts):
        for k, old in enumerate(pair):
            new = "" if k else "EVERY 10000000PTS"
            at = n * 2 + k
            put(0x15AEFE + at * 0x20, old.ljust(22).encode(), new.ljust(22).encode(), "title extend text")
            put(0x157D0A + at * 0x20, old.ljust(31).encode(), new.ljust(31).encode(), "menu extend text")

    # --- expert doll: bomb stock grows 1 -> 6, one per death ----------------
    excy = 0x12D700
    blank(excy, H("1a305000" "da05" "0c050002" "6602" "7a06" "4e75"), "expert doll bomb limit")
    put(0x1494A2, H("1a305000" "da05"), jsr(excy), "expert doll bomb limit hook")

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
