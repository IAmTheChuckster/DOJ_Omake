# build history — [game]

The project's chronological record: **every build, every commit, and the reasoning behind it.**

This file is **append-only**. Never rewrite or reorder past entries — add new ones at the top. The current state of the project lives in [`dev_notes.md`](dev_notes.md); this file answers "what happened, and why."

> **Path convention:** all paths below are repo-relative, written `[repo]\...`. Never substitute a drive letter or absolute machine path. See [Path Conventions](dev_notes.md#path-conventions-repo-relative-paths-only).

## Why this file exists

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

## Build 0 — Template state (current)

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
