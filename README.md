# DOJ Omake

A gameplay patch for DoDonPachi Dai-Ou-Jou (Japan, 2002.04.05.Master Ver, 68k Label V101)<br>
This repository holds only source, tools and notes. **No ROM data is included**; you patch your own legally owned dump.

## About

Why did I make this? Because it's fun and for my own personal research to see the capabilities of Claude.<br>
While Claude was used I put effort in making sure there are balanced gameplay.<br>
I did all the testing and planning.

## Change Notes

### Build 12 — 2026-12-04

- The live hit counter goes past 9999, up to 99999 (MAX and records still stop at 9999)

### Build 11 — 2026-12-04

- Stage tally item counts now go up to 9999 (was 999), with the full bonus

### Build 10 — 2026-12-04

- During hyper, each shot is tripled again, on top of the repeating volleys

### Build 9 — 2026-12-04

- During hyper, enemies repeat their last volley without pause (replaces the tripled bullets)

### Build 8 — 2026-12-04

- Fixed hypers held during a hyper not being dropped when it ends in a boss fight

### Build 7 — 2026-12-04

- Fixed hyper items not dropping in boss fights, and disappearing while a hyper is running

### Build 6 — 2026-12-04

- Fixed hyper shots not cancelling any bullets during boss fights

### Build 5 — 2026-12-04

- During hyper, every enemy bullet comes out as three at different speeds
- Fixed bullets passing through the big hyper shots: the cancel area now matches each shot's size

### Build 4 — 2026-12-04

- Hyper items now drop during boss battles instead of going straight into stock

### Build 3 — 2026-12-04

- During hyper, rapid-fire shots (not the laser) turn enemy bullets into stars; each gives +1 hit and fills the hyper gauge a little

### Build 2 — 2026-12-04

- Bullet cancels: a destroyed enemy turns bullets within 24 px into stars, and each cancelled bullet also cancels bullets within 10 px

### Build 1 — 2026-12-04

- Boot screen: unofficial-project disclaimer, with a `2026.12.04.BUILD 1` footer
- Title screen: `SALE BY AMI` is now `NOT FOR SALE`
- Hit gauge drains 3x slower
- When the gauge empties the hit count counts down (about 10 per second) and the next kill resumes from there
- Losing a life resets the hit count
- Hyper gauge fills 3x faster
- Program ROM renamed to `omake.u36`

## Patching the game

### Web Patcher

Open the **[Web Patcher](https://iamthechuckster.github.io/DOJ_Omake/)** (`index.html`) and drop in your merged `ddp3.zip`. It checks the CRCs and lets you download `dojomk.zip` and the `.mra`. Everything runs in your browser; nothing is uploaded.

### With Python

Put `ddp3.zip` in `roms/` and run `python patch.py`. It writes `dojomk.zip` and the `.mra` to `work/`, identical to the web patcher's output.

## Testing

This patch was tested with MAME 0.289 and Mister FPGA.<br>
It may even work on a PCB but do so on your own risk.

## Credits

- [IAmTheChuckster](https://github.com/IAmTheChuckster) — project, testing
- [Claude](https://claude.ai) (Anthropic) — reverse engineering and patcher code

## Disclaimer

This repository contains a fan-made patch for research and technical analysis. The repository does not intentionally distribute the original game ROM, executable, or game assets. Users must obtain their own copy of the original game. This project is unofficial and is not affiliated with, endorsed by, or authorized by **CAVE**. All rights to the original game and its associated intellectual property remain with their respective rights holders. No license to third-party copyrighted material is granted by this repository.
