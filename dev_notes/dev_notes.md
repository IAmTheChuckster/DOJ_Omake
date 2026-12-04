# developer notes — [game]

Everything needed to rebuild this project, understand why it is built this way, and keep it updated. Add to this file whenever a patch, tool or finding changes (see [Keeping these notes updated](#keeping-these-notes-updated)).

**Companion file:** [`build_history.md`](build_history.md) — the chronological record of every build and commit, with the reasoning behind each. This file describes the project *as it stands*; that one describes *how it got here*.

## Current State (Build 0)

**Build 0 = Template State.** The repository ships as a generic, reusable template. All game-specific values are placeholders (`[game]`, `[romset]`, etc.). To create a patcher for a specific game, replace all placeholders with actual data.

**Provenance:** the template's architecture was distilled from a working CAVE `cv1k` implementation, which proved out the hard parts — program ROM interleaving, EEPROM patching, checksum fill, and MRA embedding. That implementation ships as the worked example in `mister/`. See [`build_history.md`](build_history.md) for the build-by-build record and [Starting a New Project](#starting-a-new-project) for the steps to fork this into a new game.

### File Locations & Responsibilities

| File | Location | Role |
|------|----------|------|
| `index.html` | Repo root (`[repo]\index.html`) | **Primary patcher (web)** — browser-based UI + patching logic. This is the **main method of patching**. Edit the CONFIGURATION section at top of `<script id="core">` for your game. |
| `patch.py` | Repo root (`[repo]\patch.py`) | **Secondary patcher (Python CLI)** — supporting CLI implementation. It **must** match `index.html` data/logic exactly (byte-for-byte identical output ZIP): same constants, same patch table, same interleave/checksum logic. **Required** — implemented in `src/` and deployed to repo root; not optional. |
| `mister/[game].mra` | `[repo]\mister\` | **MiSTer core definition** — authoritative source for metadata, ROM structure, CRCs. `<rom zip="...">` dictates output ZIP filename. Ships holding `example.mra` (the worked example); replace it when starting a new project. |
| `dev_notes/build_history.md` | `[repo]\dev_notes\` | **Build history** — append-only record of every build: commits, files touched, reasoning, gotchas. Copied forward into each new project. |
| `dev_notes/dev_notes.md` | `[repo]\dev_notes\` | **These notes** — the current state of the project: structure, data, paths, workflow, findings. |
| `src/` | Repo root (`[repo]\src\`) | **Patch scripts folder** — holds scripts *you create* when making patches for this project (e.g., CLI patcher implementation, helper tools, patch generation scripts). **Not** for ROM source files — those stay in `roms/` (git-ignored). **Tracked in git** — committed to GitHub so the patch tooling travels with the project. |
| `.claude/` | Repo root (`[repo]\.claude\`) | **Temporary/work files** — excluded from git via `.gitignore`. Use for scratch files, test outputs, etc. |
| `work/` | Repo root (`[repo]\work\`) | **Your scratch folder** — excluded from git via `.gitignore`. Use for temp files, test outputs, intermediates. Never place these outside the repo. |

**Critical:** Both patchers (`index.html` + `patch.py`) live in the **repo root** and **must produce byte-for-byte identical output**. Any divergence is a bug. The `.mra` file is the single source of truth for project metadata and output ZIP naming.

**Status:** `index.html` is complete and working — **primary patching path**. `patch.py` is **required** — implemented in `src/patch.py` and deployed to repo root; it must mirror `index.html` exactly (same constants, same patch table, same interleave/checksum logic, same ZIP writer). Both patchers are part of the deliverable.

**Build 1 creates a working web patcher for a specific game.** `index.html`'s CONFIGURATION block is populated from the `.mra` (manually or via tooling). Build 1 is a **passthrough**: the output romset is a byte-for-byte mirror image of the source under a new ZIP name. See [Build 1 — Passthrough Build](#build-1--passthrough-build). `patch.py` implementation can be deferred to a later build.

**Current state is intentionally inconsistent:** `index.html` holds placeholders while `mister/` holds a real filled-in `.mra` (`example.mra`). The `.mra` is kept as the reference example of a complete core definition — it is not the template's active game.

**Next build is Build 1 — a passthrough build.** It reads the source romset ZIP from `[repo]\roms\` and the `.mra` from `[repo]\mister\`, and writes a mirror image of the romset under a new ZIP name taken from the `.mra` `<rom zip="...">` attribute. No bytes are patched. See [Build 1 — Passthrough Build](#build-1--passthrough-build) for the full specification, the acceptance criteria, and the gotchas found in the shipped `index.html` code.

**Path convention:** every location in this file is written repo-relative as `[repo]\...`. Never substitute a drive letter or absolute machine path — see [Path Conventions](#path-conventions-repo-relative-paths-only).

## Starting a New Project

The repo is a template — every game-specific value is a placeholder. To fork it into a real game, work through this list. The constants named below live in the CONFIGURATION section at the top of `<script id="core">` in `index.html`.

**Build 1 of a new project is a passthrough build** — see [Build 1 — Passthrough Build](#build-1--passthrough-build). Work through that section's rules and acceptance criteria first; the steps below describe the general shape of every subsequent build.

1. **Rename the core file** — `mister/example.mra` → `mister/<Your Game>.mra`. Replace its contents with the real core definition (game name, manufacturer, year, category, rotation, MAME version, button mappings, DIP switches, ROM list with CRCs, NVRAM config, and the `<rom zip="...">` attribute).
2. **Set the identity constants** in `index.html` — `GAME_NAME`, `GAME_SHORT`, `ROMSET_NAME`, `PATCHED_ZIP_NAME` (must equal the `.mra` `<rom zip="...">` value), `MRA_NAME` (must equal the `.mra` filename).
3. **Set `BUILD = 1`** — the template ships at `0`.
4. **Fill `FILES`** — the source romset file list: name, size, CRC32 for each file in the original romset.
5. **Fill `PATCHED`** — the list of files that get patched, and `OUT_NAMES` — their renamed output names.
6. **Fill `PATCHES`** — byte-level patches as `[address, old hex, new hex, description]`. Add `FOOTER` and `CHECKSUM_FILL` if the game needs them. **For Build 1 (passthrough) leave `PATCHES` empty** — see [Build 1 — Passthrough Build](#build-1--passthrough-build).
7. **Set `MRA_TEMPLATE`** — a direct copy of the `.mra` file content.
8. **Verify `index.html` works** — open in browser, load source romset, download patched romset, test in MAME/MiSTer.
9. **Update the `.mra` `<name>` date** to the current system date, preserving the file's existing date format.
10. **Add the source romset** to `[repo]\roms\` and verify: the web patcher runs clean, CRCs match the `.mra`, and the output ZIP is named exactly as the `<rom zip="...">` attribute specifies.
11. **Update `README.md`** — project details (game, patch description, MAME version tested) and a **Build 1** entry in Change Notes.
12. **Update `dev_notes/`** — add a Build History entry to [`build_history.md`](build_history.md) with the commit hash, and update this file's current-state sections.
13. **(Optional) Implement `patch.py`** — for CI/automation. It must mirror `index.html` exactly: same constants, same patch table, same interleave and checksum logic, producing a byte-for-byte identical output ZIP. Include the `--write-web` mode that regenerates `index.html`'s CONFIGURATION block from the `.mra` and patch data.

**Gotcha:** the `.mra` `<rom zip="...">` attribute dictates the output ZIP name. `PATCHED_ZIP_NAME` must match it exactly — a mismatch means the patcher writes a file MiSTer will not pick up.

## Build 1 — Passthrough Build

**Build 1 is a passthrough build: no gameplay patches.** Its job is to prove the whole pipeline end to end *before* a single byte is changed.

**What it does:**

1. **Read the source romset ZIP** from `[repo]\roms\`.
2. **Read the `.mra`** from `[repo]\mister\`.
3. **Write an output ZIP that is a mirror image of the input** — every file, byte for byte identical — **under a new ZIP name** taken from the `.mra` `<rom zip="...">` attribute.

No bytes are patched, no program ROMs are re-interleaved, no footer stamp is written, no checksums are filled. The ROM contents that come out are exactly the ROM contents that went in. The only things that change are the **name of the ZIP** and the **names of the files inside it**, both taken from the `.mra`.

**Why passthrough first:** it isolates every variable except the patch itself. A passthrough that reproduces the source romset byte-for-byte proves the zip reader, the CRC verification, the file-picking, the ZIP writer and the MRA emitter are all correct. Any later byte-level difference is then unambiguously caused by the patch, not by the plumbing. It also produces a working MiSTer romset, so the MiSTer/MAME test path gets exercised before gameplay tuning starts.

### What Build 1 creates

| Artifact | State at Build 0 | What Build 1 does |
|----------|------------------|-------------------|
| `patch.py` | **0-byte empty file** | **Required.** Implement in `src/patch.py`, deploy to repo root: read `[repo]\roms\*.zip`, read `[repo]\mister\*.mra`, verify, mirror through, write the output ZIP named from the `.mra`, write the `.mra` copy, and support `--write-web` to regenerate `index.html`'s CONFIGURATION block. |
| `index.html` | Logic complete, CONFIGURATION all placeholders | **Primary artifact.** CONFIGURATION block is populated manually (or via tooling) with: identity constants from the `.mra`, `BUILD = 1`, the `FILES` table, `PATCHED`/`OUT_NAMES`/`PATCHES` per the passthrough rules, and `MRA_TEMPLATE` copied from the `.mra`. A passthrough branch is added to the build path. |
| `mister/<game>.mra` | Worked example | Renamed for the target game, `<name>` date refreshed to the current system date, `Build 1` in the `<name>`. |
| `roms/` | Empty `keep` | Holds the source romset ZIP (git-ignored — never committed). |
| `README.md` | Build 0 entry | Append a `### Build 1 — <date>` entry. |
| `dev_notes/build_history.md` | Build 0 entry | Append a Build 1 entry with the commit hash(es), what changed, why, gotchas. |

### Passthrough rules

- **Source of truth:** the `.mra`. It supplies the output ZIP name (`<rom zip="...">`), the file names (`<part name="...">`), and the expected CRC32 of every part.
- **File matching is by CRC32 + size, not by name.** The `.mra`'s part names generally differ from the source romset's file names — the worked example's `.mra` names its parts `cv01-u34fever.bin` while the MAME source ships `cv01-u34.bin`. `index.html`'s `pickEntries()` already falls back to a CRC match for exactly this case; `patch.py` must match that behaviour.
- **Names inside the output ZIP come from the `.mra`**, not from the source romset. That is what makes MiSTer able to find the parts. In the current design this is the `OUT_NAMES` map (source name → `.mra` part name).
- **Contents are untouched.** Every output file is byte-identical to its source file.
- **`PATCHES` is empty** and the footer stamp is inactive, so the ROM bytes cannot drift.
- **Output ZIP name** is exactly the `.mra` `<rom zip="...">` value — no suffixes, no build numbers.

### Acceptance criteria

- The web patcher (`index.html`) on the source romset produces a ZIP named exactly as `<rom zip="...">`, containing every source file, with contents byte-identical to the source and names matching the `.mra` parts.
- Every file's CRC32 matches its `.mra` `<part>` entry.
- The patched romset boots in headless MAME with the setname from the `.mra`, and MiSTer loads the `.mra` against it.
- **`python patch.py` on the same source romset produces the same ZIP; the two outputs are byte-for-byte identical.**

### Gotchas found while reading `index.html`

These are the places where the shipped template's code will throw on a passthrough build, or where the two patchers can silently disagree. Each one is a Build 1 task.

1. **The footer patch always fires.** `applyPatches()` appends `footerPatch()` to the patch list unconditionally. With `FOOTER = [0x000000, ""]` it throws `footer text too long` (the stamp text is longer than the empty original string), so Build 1 must make the footer stamp *skippable* rather than merely empty. Any ROM byte the footer writes would break the byte-for-byte mirror.
2. **The build path requires two program ROMs.** `build()` throws `Need two program ROMs to patch` unless `PATCHED` has at least two entries. A passthrough has an empty `PATCHED`, so Build 1 needs a branch that skips the interleave/patch stage entirely and copies files straight through.
3. **`state.result` is `null` before the patch stage.** `zipItems()` dereferences `state.result[n]`, which throws on `null`. The passthrough branch must populate it (or `zipItems()` must be made null-safe).
4. **The checksum fill is already a safe no-op at `[0x000000, 0x000000]`.** The fill loop is empty, and the per-lane `need` is `0` because the lane sums are computed from the same buffer, so no bytes are written. No change needed — but do not "fill in" the real values until a build actually patches the ROM.
5. **The interleave code is game-specific and stays dormant in Build 1.** `applyPatches()` hardcodes a two-file even/odd interleave, while the worked example's `.mra` declares `<interleave output="16">`. Passthrough does not touch it. Do not generalise it until a build actually needs it.
6. **The ZIP writer is deterministic — but only if `patch.py` matches it.** `writeZip()` writes every entry with a fixed DOS timestamp (1996-12-24 23:32), method 8, and does not carry over the input ZIP's timestamps or extra fields. `patch.py` must use the same fixed timestamp and compression to be comparable. Note that JavaScript's `CompressionStream("deflate-raw")` and Python's `zlib` do not necessarily emit the same deflate stream at the same level; if the ZIP bytes differ while the *contents* match, compare the extracted files rather than the archives, or pin both sides to stored (method 0) entries.
7. **`roms/` is git-ignored** — the source ZIP stays local and is never committed. Only `roms/keep` is tracked.
8. **The `.mra` `<name>` date is refreshed even though no ROM changes.** Build 1 still ships an `.mra`, so its `<name>` date goes to the current system date and its build number becomes `1`, preserving the file's existing date format.
9. **The `.mra` `<part>` CRC32 values describe the *output* files.** In a passthrough they equal the source romset's CRCs, so they can be filled directly from the source ZIP.
10. **`mraText()` cannot rewrite a part name that already carries the output name.** It builds its regex from the *source* name — `<part name="cv01-u34(?:patched)?\.bin"` — so it matches a `.mra` that still holds source names and rewrites them to output names. A passthrough `.mra` that already holds the output names (`cv01-u34fever.bin`) is not matched, and its CRC is not refreshed either. That is harmless *only* because in a passthrough the `.mra` CRC already equals the source CRC. If the `.mra` CRCs are stale, they will silently ship stale — so fill them from the source ZIP at generation time rather than relying on the browser to correct them.

## First-Time Verification (Reference Implementation)

The repo ships with a working reference implementation. To verify the toolchain before starting a new project:

**Step 0: Verify source ROM runs in MAME (before any patching)**

1. **Place source romset** — Put the source zip (`[romset].zip`) in `[repo]\roms\`. The patcher will detect and use whatever `*.zip` is present.
2. **Copy source ROM to WSL MAME** — Place the source zip in `\\wsl$\Ubuntu-24.04\home\mame_dev\mame\roms\`
3. **Run MAME with source ROM** — `wsl -d Ubuntu-24.04 -u mame_dev /home/mame_dev/mame/bin/<mame_binary> <romset_name> -rompath /home/mame_dev/mame/roms -skip_gameinfo -str 10 -video none -sound none`
4. **Confirm source ROM boots and runs** — This validates the ROM set is correct and MAME is configured properly before any patching begins.

**Step 1: Verify patcher pipeline**

5. **Open `index.html`** in a browser — Load the romset, verify all files pass CRC/SHA-1 checks
6. **Download patched romset** — Click "Download complete romset" → output zip named **exactly** from `.mra` `<rom zip="...">` attribute (internal files renamed to `.mra` `<part name="...">`)
7. **Rename for MAME** — MAME expects the original MAME romset ZIP name and internal file names. **Rename the output ZIP to the MAME-supported romset name** (e.g., `ddpverl.zip` → `ddpdfk.zip`). If needed, extract and rename internal files to match MAME's expected names for that setname.
8. **Copy renamed patched ROM to WSL** — Place the renamed zip in `\\wsl$\Ubuntu-24.04\home\mame_dev\mame\roms\`
9. **Run MAME with patched ROM** — Use the MAME setname (original romset name), not the `.mra` `<setname>`
10. **Compare to `.mra`** — Confirm:
    - Game boots with MAME setname
    - Program ROMs renamed per `OUT_NAMES` (CRCs match `.mra` `<part>` entries)
    - All other roms match `.mra` `<part>` CRCs
    - Gameplay patches apply as expected
11. **(Optional) Run `patch.py`** — `python patch.py` on same source romset; confirm byte-for-byte identical output ZIP. *Skip if `patch.py` is not implemented — it ships empty.*

This validates the entire pipeline before replacing with your own game data. **The web patcher (`index.html`) is the primary verification path.**

## Patch Update Workflow

When a new patch or patcher change is made:

1. **Update `index.html`** (primary) — Modify `FILES`, `PATCHES`, `PATCHED`, `OUT_NAMES`, `MRA_TEMPLATE`, `BUILD`, `FOOTER`, `CHECKSUM_FILL`
2. **Update `patch.py`** — Apply identical changes (same data structures, same logic). **Required** — both patchers must stay in sync.
3. **Update `mister/[game].mra`** — Keep in sync with `MRA_TEMPLATE` (CRCs, `<name>` date/build)
4. **Increment `BUILD`** — Both patchers get the new build number
5. **Verify** — Run the web patcher on clean source romset; confirm it produces correct output. Run `python patch.py` and confirm byte-for-byte identical output ZIP.
6. **Commit** — One logical commit per build where practical; the message states *what* changed
7. **Update `README.md` Change Notes** — Append a `### Build <N> — <date>` entry with what changed and why
8. **Update `dev_notes/`** — Add a **Build History** entry to [`build_history.md`](build_history.md) with the commit hash(es) from step 6, what changed, why, and any gotchas; then update this file's current-state sections (data structures, file paths, testing procedures, workflow)

## Output Naming & Build Number

- **Output ZIP:** Named **exactly** from the `.mra` `<rom zip="...">` attribute. No suffixes, prefixes, or build numbers are appended — the patcher outputs the filename as written in the MRA (e.g., if `<rom zip="dfeveronfever.zip">`, the output is `dfeveronfever.zip`).
- **Internal ROM names:** Files inside the output ZIP are also renamed to match the `.mra` `<part name="...">` entries (e.g., `cv01-u34.bin` → `cv01-u34fever.bin`).
- **MAME compatibility note:** MAME expects the *original* MAME romset ZIP name and internal file names. The MiSTer `.mra` uses different names. **After patching, you must rename the output ZIP back to the MAME-supported romset name** (e.g., `ddpdfk.zip` → `ddpverl.zip` for MiSTer, then rename back to `ddpdfk.zip` for MAME). The internal file names must also match what MAME expects for the setname you're using.
- **Output MRA:** `[game].mra` (updated each build; `<name>` date and build number refreshed)
- **`BUILD` constant:** Start at **`0`** (template). Increment by **1** each patcher update. Used only in the MRA `<name>` field and patcher UI — **not** in the output ZIP filename.

## Rules

### Path Conventions (Repo-Relative Paths Only)

**All temporary and work folders must live inside the repo, and must be referred to using repo-relative paths — never absolute machine-specific paths.**

| Rule | Correct | Wrong |
|------|---------|-------|
| Write temp/work output to a folder inside the repo | `[repo]\work\` | `d:\repo name\work\` |
| Reference a repo file in notes, docs, code, or prompts | `[repo]\index.html` | `D:\GitHub\Arcade_Template\index.html` |
| Reference a repo folder | `[repo]\mister\`, `[repo]\roms\` | `C:\Users\<you>\...\mister\` |
| Reference a non-repo path (e.g. WSL MAME roms) | `\\wsl$\Ubuntu-24.04\home\mame_dev\mame\roms\` *(exact literal, unchanged)* | — |

- **`[repo]`** means "the root of this repository, wherever it happens to live on the current machine." It is a placeholder, not a literal folder name. Do not substitute a drive letter, user name, or folder path.
- **Never hardcode** an absolute path (`C:\...`, `D:\...`, `/home/...`, `/mnt/c/...`) for anything inside the repo. The template is copied to many machines; a hardcoded path breaks it everywhere else.
- **Reason:** this repo is a template that gets cloned into different folders on different drives. Paths written into notes, scripts, patchers, or CLAUDE.md must survive that move.
- **Temp/work folders:** keep every scratch file, test output, and intermediate artifact under `[repo]\.claude\` (Claude temp/work — git-ignored) or `[repo]\work\` (your own scratch — git-ignored). Nothing temporary goes outside the repo tree, and nothing temporary gets committed.
- **Relative paths in code:** in `index.html` and `patch.py`, resolve paths relative to the script's own location (e.g. `Path(__file__).parent / "roms"`), never against the current working directory or an absolute location.
- **Exception — external toolchains:** paths outside the repo that are genuinely part of the external setup (the WSL MAME install, for example) stay exactly as they are, since those are machine-specific by nature. Only *repo* paths get the `[repo]\` treatment.

### MRA Date Field

If the `.mra` file contains a date in the `<name>` field (e.g., `[game] (DD/MM/YY Build N)`), **update it to the current system date** on every build. The date format may differ (DD/MM/YY, YYYY-MM-DD, etc.) — preserve whatever format the file uses, just update the value.

### CRC Synchronization

When patchers produce new patched files with new CRCs, the `.mra` file's `<part>` entries must be updated with those same CRCs. They represent the same post-patch rom files and must stay in sync.

### MRA as Source of Truth

The `.mra` file is the authoritative source for project metadata:
- Game name, manufacturer, year, category, rotation, MAME version
- Button mappings, DIP switch definitions
- ROM interleave structure, memory maps
- NVRAM/high-score configuration
- Output ZIP filename via `<rom zip="...">`

When updating `index.html` or `patch.py` constants (e.g., `PATCHED_ZIP_NAME`, `MRA_NAME`, `MRA_TEMPLATE`), **reference the `.mra` file** for these values rather than hardcoding them separately. The `MRA_TEMPLATE` constant in the patchers should be a direct copy of the `.mra` file content.

## Testing with Headless MAME on WSL

**Phase 1: Verify source ROM (run this first, before any patching)**

1. **Check `[repo]\roms\`** for source romset ZIP (`<romset>.zip`). If present, use it as the source for patching.
2. **Copy source ROM to WSL MAME** — Place the source zip in `\\wsl$\Ubuntu-24.04\home\mame_dev\mame\roms\`
3. **Run headless MAME with source ROM** as `mame_dev` user:
   ```bash
   wsl -d Ubuntu-24.04 -u mame_dev /home/mame_dev/mame/bin/<mame_binary> <romset_name> -rompath /home/mame_dev/mame/roms -skip_gameinfo -str 10 -video none -sound none
   ```
   (PowerShell equivalent available)
4. **Confirm source ROM boots and runs** — Validates the ROM set is correct and MAME is configured properly.

**Phase 2: Verify patched ROM (after patcher produces output)**

5. **Run patcher** (`index.html` — primary; `patch.py` if implemented) to produce patched output ZIP (named exactly from `.mra` `<rom zip="...">`, with internal files renamed to `.mra` `<part name="...">`).
6. **Rename for MAME** — MAME expects the original MAME romset ZIP name and internal file names. **Rename the output ZIP to the MAME-supported romset name** (e.g., `ddpverl.zip` → `ddpdfk.zip`). If needed, extract and rename internal files to match MAME's expected names for that setname.
7. **Copy renamed patched ZIP** to `\\wsl$\Ubuntu-24.04\home\mame_dev\mame\roms\`.
8. **Run headless MAME with patched ROM** — Use the MAME setname (original romset name), not the `.mra` `<setname>`.
9. **Compare** — Verify the patched romset boots and matches the `.mra` expectations (CRCs, setname, rom names, interleave structure).
10. **Regression test** — Compare behavior between source and patched roms (scores, gameplay mechanics, etc.).

- MAME build appropriate for target hardware (e.g., `cv1k` for Cave CV1000)
- Source romset location: `[repo]\roms\<romset>.zip` (patchers read from there)
- Patched romset destination: `\\wsl$\Ubuntu-24.04\home\mame_dev\mame\roms\` (filename from MRA `<rom zip="...">`, then renamed for MAME)

## Keeping These Notes Updated

**Three files, three audiences — do not duplicate content between them:**

| File | Holds | Audience |
|------|-------|----------|
| `README.md` → **Change Notes** | Concise changelog: version, date, one-line summary of what changed | Someone browsing the repo on GitHub |
| [`dev_notes/build_history.md`](build_history.md) | Full engineering record: **build history with commits**, reasoning, gotchas | Someone taking over the project, or you returning to it months later |
| `dev_notes/dev_notes.md` (this file) | Current state: structure, data, paths, workflow, findings | Anyone working on the project today |

**README Change Notes entry format** — for each build, append:

```
### Build <N> — <date>

- What changed (patch data, file paths, MAME version, workflow)
- Why it changed
```

**After Build 1 is complete:** Remove the `### Build 0 — Template state` entry from `README.md`. The README should only contain real builds (Build 1+), not the template placeholder.

**This file** must reflect the *resulting* state, not the history: data structures, file paths, testing procedures, workflow. If a change alters how the project is built or understood, update the relevant section here — but the chronological record lives in [`build_history.md`](build_history.md).

**The goal:** the `dev_notes/` directory is copied forward into every new project. Someone who has never seen this repo should be able to read both files and continue the work without archaeology — no digging through `git log`, no guessing what a build number means, no re-deriving why a design decision was made.

### Commit discipline

- **One build = one logical commit** where practical. If a build needs several commits, list them all in the Build History entry.
- **Commit messages** state *what* changed. The Build History entry states *why* — the two are complementary, not duplicates.
- **Never commit ROM data.** `roms/` is git-ignored; only `roms/keep` (an empty placeholder) is tracked so the folder survives a clone.
- **Reference commits by short hash** (e.g. `a1b2c3d`). Use `git show <hash>` to recover the full diff when an entry needs more detail.
