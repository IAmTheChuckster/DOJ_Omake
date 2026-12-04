# DOJ Omake

A gameplay patch for DoDonPachi Dai-Ou-Jou (Japan, 2002.04.05.Master Ver, 68k Label V101)<br>
This repository holds only source, tools and notes. **No ROM data is included**; you patch your own legally owned dump.

## About

Why did I make this? Because it's fun and for my own personal research to see the capabilities of Claude.<br>
While Claude was used I put effort in making sure there are balanced gameplay.<br>
I did all the testing and planning.

## Change Notes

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

Build 1 was tested with MAME 0.289 (`ddpdoj`). It has not yet been tested on MiSTer.<br>
Hyper activation and player 2 are untested.<br>
It may even work on a PCB but do so on your own risk.

## Credits

- [IAmTheChuckster](https://github.com/IAmTheChuckster) — project, testing
- [Claude](https://claude.ai) (Anthropic) — reverse engineering and patcher code
- **[FPGA Core Developer]** — core used for testing (replace with actual developer)

## Disclaimer

This repository contains a fan-made patch for research and technical analysis. The repository does not intentionally distribute the original game ROM, executable, or game assets. Users must obtain their own copy of the original game. This project is unofficial and is not affiliated with, endorsed by, or authorized by **CAVE**. All rights to the original game and its associated intellectual property remain with their respective rights holders. No license to third-party copyrighted material is granted by this repository.
