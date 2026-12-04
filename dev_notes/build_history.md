# build history — DOJ Omake

The project's chronological record: **every build, every commit, and the reasoning behind it.**

This file is **append-only**. Never rewrite or reorder past entries — add new ones at the top. The current state of the project lives in [`dev_notes.md`](dev_notes.md); this file answers "what happened, and why."

> **Path convention:** all paths below are repo-relative, written `[repo]\...`. Never substitute a drive letter or absolute machine path. See [Path Conventions](dev_notes.md#path-conventions-repo-relative-paths-only).

## Build 15 — 2026-12-05

- **Bees start uncovered.** The two hidden-bee objects (`174FB8`, `175134`) jump from their on-screen check (`174FF4`, `175178`) to their uncover path (`17508E`, `1751B0`), skipping the `1845CC` scoring call made on uncovering.
- **Tested in MAME** (attract demo): bee items spawn earlier than before and two were collected; the sprite was confirmed by moving one item to mid-screen. **Not tested:** the `175134` variant specifically, later stages, perfect bonus, player 2, MiSTer.

## Build 14 — 2026-12-05

- **Bee score with the full count.** The game treats a BCD count of 8000 or more as negative and pays x1 (`17E4D0`), so Build 12's 9999 cap also paid x1. The cap is replaced: the hooks at `17E410`/`17E38A` pass the fifth digit in `81F910`, `17E4C8` jumps to a stub at `12D4A0` that adds value x 10000 per unit, and the pop-up (`17FA8A`) draws the extra digit from item field `+$20`.
- **Tested in MAME** (attract demo, fifth digit forced to 1): two pickups added about 10.18 million each; pop-up shows the extra digit, partly hidden by the ship in the captures. **Not tested:** player 2, counts 8000-9999, MiSTer.
- **Bomb cap report:** expert doll seemed capped at 2; the user then saw 3 after two deaths on MiSTer. MAME reaches 6, icons included. No change made.

## Build 13 — 2026-12-05

- **Extends.** Score tables `186750` (first) and `186760` (step, bit 31 = repeat) set to every 10,000,000 for all three extend settings. Stock limit 20 to 5 (`1827BC`, `152A12`, `152A58`, `15236A`, `152382`). At the score extend the next threshold now advances even when the stock is full, so missed extends are not banked.
- **Text.** Title (`15AEF8`..) and service menu (`157D0A`..) lines now read `EVERY 10000000PTS`.
- **Expert doll bombs.** Bomb maximum (`81037F`) grows per death up to twice the start value from the table at `154404`; the expert doll's start of 1 now allows 6 (stub at `12D700`).
- **Tested in MAME** (1P, score and lives poked): extends at 10M and, with a full stock, no extra life; bombs 1 to 6 over deaths; title text. **Not tested:** player 2, other dolls, other extend settings, the service menu, MiSTer.

## Build 12 — 2026-12-04

- **Fifth hit digit** in `81F900`/`81F902` (previous count at `81F908`/`81F90A`). A per-frame watcher in the shot loop dispatcher carries, borrows and clears it; the count-down may now borrow through 0000. Code at `12D280`; the resume stubs moved to `12D600`.
- Big counter draws a fifth digit (1P moves right one place). Item values that use the count are held at 9999 past that.
- **Gotcha:** a blanket replace of the dispatcher call also rewrote the new routine into calling itself, which crashed on the first hit.
- **Tested in MAME** (1P): 9980 to 11396, display, and 10000 to 9999 count-down. **Not tested:** player 2, 99999 clamp, stage change above 9999, MiSTer.
- **Remaining:** Build 13 MAX, Build 14 result screens and rankings.

## Build 11 — 2026-12-04

- **Counts to 9999.** Counters `817D28`-`817D2E`: limit patched at 14 sites.
- **Tally maths.** Bonus values are 16-bit, so one unit is now ten old units (`18BEC8`.. `18BF34`), counted down by one with award `$100`; extra zero and fourth count digit drawn from stubs at `130B00`.
- **Gotcha:** the award is a BCD long, so `d0` needs `move.l`; a `move.w` left junk in the high word and maxed the score.
- Without a button press the countdown takes one frame per item on the top row and two on the bottom.
- **Tested in MAME** at the stage 1 tally with counts forced to 9999 (skip) and 300 (countdown): score gain exact. Player 2 and MiSTer not tested.

## Build 10 — 2026-12-04

- Build 5 tripling restored inside the Build 9 spawn wrapper (`VOLLEY_SPEED`), so real and repeated shots both come out as three. Checked briefly in MAME; bosses, later stages, player 2 and MiSTer not tested.

## Build 9 — 2026-12-04

- **Never-ending bullets in hyper.** Replaces Build 5's tripling. Both bullet creation routines record each shooter's last volley (`a6`, `d0-d6`, `a4-a5`, offset from the shooter) in 48 slots at `81F000`-`81F8B0`; the shot loop dispatcher replays each every `STREAM_PERIOD` frames while the shooter is alive. Slots are cleared outside hyper. Code at `130800`.
- **RAM choice.** `81DDD2`-`81FE76` stayed zero through about 10 minutes of MAME attract and early play. Later stages and bosses were not checked.
- **Tested in MAME:** bullet spawns rise during hyper, slots empty when it ends, no crash. **Not tested:** bosses, later stages, player 2, MiSTer, real slowdown.

## Build 8 — 2026-12-04

- **Real cause of missing boss drops.** Hypers earned during a hyper are held (`81B484`) and released as items by `185906`/`185968` when it ends. With the boss flag `81B488` set, that routine returned without releasing. `18590C`/`18596E` now always release.
- **Build 7's two changes are removed** (`185A00`/`185AA0` and `17D84E`/`17DB52`); they were aimed at the wrong place. Build 4's patch stays.
- **Tested in MAME** with the boss flag forced: Build 6 ends the hyper with the item still held; Build 8 drops it. Not tested on a real boss, player 2 or MiSTer.

## Build 7 — 2026-12-04

- **Boss drops during hyper.** Build 4 still auto-stocked the hyper if one was running. With the boss flag set, `185A00`/`185AA0` now branch straight to the item drop.
- **Items were destroyed during hyper.** The item update (`17D84E`/`17DB52`) turns an on-screen hyper item into a pickup effect while that player's hyper runs; that branch is now skipped. This applies outside boss fights too.
- **Tested in MAME** with the boss flag forced during hyper: the item drops, stays about 8 s, and picking it up raises `81B400` from 0 to 1. **Not tested:** a real boss, player 2, MiSTer. `81B400` = 5 still blocks drops (original behaviour).

## Build 6 — 2026-12-04

- **Boss fight cancels.** The cancel was hooked into the combo routine, which exits early when `813059` bit 0 or `81DCC2` bit 3 is set; a boss video showed no cancels at all. It now runs from the shot update loop (`152C7A`).
- **Tested in MAME** by forcing each of those flags during hyper (not a real boss): Build 5 cancels nothing, Build 6 cancels. Which flag a boss sets is not confirmed.

## Build 5 — 2026-12-04 (commit `53e37e6`)

Files: `[repo]\src\patch.py`, `[repo]\patch.py`, `[repo]\index.html`, the `.mra`.

- **Tripled bullets in hyper.** Enemy types have no shared fire timer, so the two bullet creation routines (`17FD16`, `17FFBE`) are wrapped to spawn three bullets while either hyper flag is set. The speed is the high word of `d0`. Code at `130800`.
- **Hyper shot cancel box.** The fixed box (16 x 10 px) was much smaller than the hyper shots, so bullets visibly passed through them (reported in a boss fight). The box now comes from the shot entry (`+12` along, `+14` across) plus `SHOT_PAD`.
- **Tested in MAME:** both ship types cancel during a real hyper; bullet spawns come in threes during hyper. **Not tested:** an actual boss fight, player 2, MiSTer.



This repo is a **template** that gets forked into a new project per game. When that happens, the whole `dev_notes/` directory is copied forward. The new project then needs to answer two different questions, and this split keeps each answer in the right place:

| Question | Answered by |
|----------|-------------|
| "How does this project work right now?" | [`dev_notes.md`](dev_notes.md) — current state, rewritten each build |
| "What has been done to it, and why?" | **this file** — chronological record, appended to each build |

A new project inherits the full engineering record without anyone having to dig through `git log`, guess what a build number means, or re-derive why a design decision was made.

## Relationship to the README

Three files, three audiences — do not duplicate content between them:

| File | Holds | Audience |
|------|-------|----------|
| `README.md` → **Change Notes** | Concise changelog: version, date, one-line summary | Someone browsing the repo on GitHub |
| `dev_notes/build_history.md` (this file) | Full engineering record: commits, files touched, reasoning, gotchas | Someone taking over the project, or you returning months later |
| `dev_notes/dev_notes.md` | Current state: structure, data, paths, workflow, findings | Anyone working on the project today |

The README says *what* changed. This file says *what changed, where, and why*. `dev_notes.md` describes the project as it stands.

## Entry format

Newest entry first, directly below the "Build N" heading:

```
### Build <N> — <YYYY-MM-DD>

**Commits:** `<short-hash>`, `<short-hash>`

**What changed:**
- `<file>` — what changed in it and why

**Why:** the reasoning behind the build

**Gotchas:** things that will cost time to rediscover
```

Rules:

- **One build = one logical commit** where practical. If a build needs several commits, list them all.
- **Commit messages** state *what* changed; these entries state *why*. Complementary, not duplicated.
- **Reference commits by short hash** (e.g. `a1b2c3d`). Use `git show <hash>` for the full diff.
- **Include the gotchas.** An entry that only lists files is nearly as useless as the commit log itself.

---

## Build 4 — 2026-12-04

**Commits:** the commit titled "Builds 2-4: bullet cancels and hyper changes".

**What changed:** `patch.py` branch at `0x1859FE` (2P `0x185A9E`) from `beq` to `bra`; `omake.u36` CRC `f81cbdfc`.

**Why:** while `0x81B488` is set (taken to be the boss flag) a full gauge was stocked directly with no item. The original direct award also appears to trigger a bullet cancel (`0x81B1B4`), which no longer happens outside hyper.

**Tested:** only by forcing the flag in stage 1; no real boss, player 2 or MiSTer.

---

## Build 3 — 2026-12-04

**Commits:** the commit titled "Builds 2-4: bullet cancels and hyper changes".

**What changed:** `patch.py` (hyper shot cancel; `SHOT_RX`, `SHOT_RY`, `SHOT_METER`), regenerated `index.html` and `.mra` (`omake.u36` CRC `0b38b3c0`).

**How it works:** wraps the per-frame count-down hook; while `0x81B3E2` (2P `0x81B3E4`) is set, tests live bullets against the shot table `0x8104E6` (2P `0x810BA6`, 36 entries of 0x30). Code at `0x1304B0`. The laser does not use that table.

**Gotchas:** the blank run holding `0x12AC00` code ends at about `0x12B1E9`; check that any new area is all zeros in the decrypted program. A real hyper can be tested by setting `0x81B3EE` near 2399, collecting the item and pressing bomb.

**Untested:** slowdown in dense patterns, player 2, MiSTer.

---

## Build 2 — 2026-12-04

**Commits:** the commit titled "Builds 2-4: bullet cancels and hyper changes".

**What changed:** `patch.py` (chain bullet cancel, `ENEMY_R`, `CHAIN_R`, `STAR`), regenerated `index.html` and `.mra` (`omake.u36` CRC `a35059d9`).

**How it works:** hooks the scoring routine `0x1845CC`; a kill is `d1` bit 4 with enemy health `A6+0x18` < 0. Bullet table `0x817D30`, 210 entries of 0x40 bytes (live = top bit; position at +2, +4, in 1/64 px). Stars via the game's `0x17E1BE`. Pending positions are kept on the stack. Code at `0x12B100`.

**Untested:** long chains and slowdown, sideways scrolling, bosses, multi-part enemies, scoring side effects, player 2, MiSTer.

---

## Build 1 — 2026-12-04

**Commits:** the commit titled "Build 1: DOJ Omake patch and patchers".

**What changed:**
- `src/patch.py` (copied to `patch.py`) — all patch data, tuning constants, `--write-web`
- `index.html` — DOJ patcher, data generated by `patch.py --write-web`
- `mister/DoDonPachi Dai-Ou-Jou Omake.mra` — name/date/build, `omake.u36` and CRC `09b9542d`
- Gameplay and text patches as listed in the README

**Why:** the user chose to put all tested changes in Build 1 instead of a passthrough build.

**Gotchas:**
- Base set is `ddpdoj` (inside merged `ddp3.zip`), not `ddp3`.
- The title lettering is one sprite per letter from a table, not the ASCII string; the table was relocated.
- A new chain's second hit forces count = 1 in a second place; both sites are patched.
- A bomb appears to clear the chain in the original too; left unchanged.
- Blank areas `0x12AC00`-`0x12B100` and RAM `0x81B3F6/7` are not proven unused over a full game.
- Untested: MiSTer, hyper activation, player 2.

---

## Build 0 — Template state

**Commits:** the initial commit of this repository — the template as shipped, with no prior history.

**What it is:** the shipped template. All game-specific values are placeholders. `BUILD = 0`.

| File | Contents |
|------|----------|
| `index.html` | Web patcher — browser-based UI + patching logic. Constants are placeholders (`GAME_NAME`, `ROMSET_NAME`, `PATCHED_ZIP_NAME`, `MRA_NAME`), `BUILD = 0`, `PATCHED`/`OUT_NAMES` empty, `PATCHES` reduced to examples, `MRA_TEMPLATE` empty. |
| `patch.py` | **Empty placeholder** — the CLI patcher and its `--write-web` flag are not implemented yet. `index.html` comments still reference the flag. **Required for Build 1** — must be implemented in `src/` and deployed to repo root, matching `index.html` byte-for-byte. |
| `mister/example.mra` | A real, filled-in MiSTer core definition (CAVE `cv1k`, Build 29). Kept as the **worked example** of a complete core — it does **not** match the placeholder state of `index.html`. Replace it when starting a new project. |
| `roms/` | Holds only an empty `keep` placeholder so the folder survives a clone. **No ROM data is included.** |
| `dev_notes/` | These notes plus [`build_history.md`](build_history.md). |
| `src/` | Empty folder added for patch-making scripts — scripts *you create* when making patches (CLI patcher, helpers, patch generators). **Not** for ROM source files (those stay in `roms/`). **Tracked in git** — committed to GitHub so the patch tooling travels with the project. |

**Why it looks like this:** the template's architecture was distilled from a working CAVE `cv1k` implementation, which proved out the hard parts — program ROM interleaving, EEPROM patching, checksum fill, and MRA embedding. That is why `patch.py` and `index.html` must stay byte-for-byte identical: the Python side is intended to generate the web side's constants (`--write-web`).

**Gotchas:**
- `patch.py` is an **empty placeholder** — the CLI patcher is not implemented. The web patcher in `index.html` is the only working path.
- The `.mra` in `mister/` does **not** match the placeholder state of `index.html`. A new project replaces it.
- No ROM data is included; `roms/` holds only an empty `keep` placeholder.
- `.gitignore` excludes `roms/`, `.claude/`, and `work/`. `roms/keep` is force-tracked so the folder survives a clone.

---

### Reference: what a filled-in game looks like vs the template

The fastest way to see which parts of the template are structural and which are game-specific. The right-hand column is the shipped worked example.

| | Template state (Build 0) | example.mra (worked example) |
|---|---|---|
| Core | *(none — placeholder)* | CAVE `cv1k` |
| Program ROMs | *(empty)* | **16-way interleave** (`<interleave output="16">`) |
| Extra ROM types | *(empty)* | Program (interleaved) + EEPROM + sound + layer 0 + layer 1 + sprites |
| Patches | *(examples only)* | CRC skip, slow-loop skips, EEPROM C-button enable |
| Checksums | *(empty)* | CRC32 + **lane checksums** (`laneSum` helper) and `CHECKSUM_FILL` |
| NVRAM | *(none)* | 526 bytes + high-score RAM init |
| Build | 0 | 29 |

**Transferable lessons:**

- A `.mra` with an `<interleave>` block means the patcher must handle lane ordering — the Python and JS implementations have to agree exactly or the output ZIP differs.
- `FOOTER` and `CHECKSUM_FILL` are game-specific offsets; leaving them at `0x000000` is a valid template state but a real game needs the correct values from the `.mra` and the ROM.
- The `<rom zip="...">` attribute is the single source of truth for the output filename — do not derive it from the MRA filename.
