<!-- SPDX-License-Identifier: MIT -->
# Status

Every rung, its command, its count, and the commit and date it was measured (charter
methodology, "Documents"). Tier: `x-python`, the reference CD-ROM² / Super CD-ROM² / Arcade Card
add-on, on pcengine-python. The numbers are taken from [restart.md](restart.md) and the m7-m9
records as they stand; this file re-measures nothing except the quick suite (the "today" row).

**The commits.** The history before `58fb4bf` was removed on 2026-11-21, so the commits the
records name are on no branch now; `58fb4bf` committed the clean rewrite's tree as one commit and
`git diff 58fb4bf HEAD -- src` is empty. The base board each row ran on is named (pcengine-python
`03ac699` is the board main pins today as `2a3768f`, after that repository's own history reset).
What was compared is first screens and openings, mostly by eye: no disc was played through,
Geargrafx is an emulator run as a closed box (tier 5), and nothing here ran on a real console.

## Rungs

| Rung | Command | Count | Commit, date |
| --- | --- | --- | --- |
| Quick suite, today | `pytest -q` | 104 passed, 2 deselected (slow); CPython 3.14.4, the repository's `.venv` (base board installed at `03ac699`, core at `6ce348e`: the trees main pins after the history resets; not a fresh install from the pins) | `f2f7be3` (the SPDX headers), 2026-12-02 |
| Quick suite, PyPy and CPython | `pytest -q` | 104 passed | on base `03ac699`, 2026-11-19 |
| Slow: the System Card boot and a save state taken while the BIOS reads (`$PCE_SYSTEM_CARD`) | `pytest -q -m slow` | 2 passed | on base `03ac699`, 2026-11-19 |
| Six disc boots, 3,000 frames each (three Arcade Card discs, three CD-ROM²) | `scripts/cd_boot.py` (`--png-at 1000,2000,3000 --adpcm-writes 40`, `--arcade`) | the same drive commands and texts, ADPCM samples and pictures as before the base board's rewrite (every picture moved 8 dots left with the base board's display start); table in restart.md | on base `3318027`, 2026-11-19 (not rerun on `03ac699`, which no disc run reaches) |
| Arcade Card discs against Geargrafx (closed box) | m9-record.md, "Disc results" | 3 of 3 boot and match at the frames compared | 2026-11-09; stands by the identical pictures of 2026-11-19 (Geargrafx not rerun) |
| Subchannel Q stream | | not built | |
