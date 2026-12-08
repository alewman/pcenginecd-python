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
| A CHD read in place (chd-python `152756d`) in place of chdman's extraction | `tests/test_disc.py` (a chdman-made CHD against its cue, every LBA); `Disc.from_cue` of the Redump cue/BINs against `Disc.from_chd` of their CHD (chdman 0.285, default codecs); `scripts/next_due_check.py` 900 frames, RUN at 449, the cue and the CHD, then `cmp` | 107 passed, 3 deselected (PyPy 3.11, the base board from the local pcengine-python 4fd534c); Insanity (USA) (Unl) 94,581 sectors and Ryuuko no Ken (Japan) (FACT) 206,644: **0 differ**, the tracks and state identity equal; next_due_check on Insanity: **identical** (900 lines). pcenginecd-rust branch `chd` reads the CHDs itself: its disc cases against this board's traces (its docs/status.md) | `14f0af8`, 2026-12-07 |
| Quick suite, today | `pytest -q` | 106 passed, 3 deselected (slow); CPython 3.14.4, the repository's `.venv` with the base board from pcengine-python `4fd534c`'s tree on `PYTHONPATH` (core installed at `6ce348e`) | `a5ebf53` (socket 5's `next_due`), 2026-12-04 |
| Quick suite, the base board on the HuC6270 core (repin to pcengine-python `2ce9079`, huc6270-python `bd8ac38`) | `PYTHONPATH=<base tree>/src pytest -q`, the base at `96f132e` (before) and `2ce9079` (after) | CPython 3.14.4: 106 passed, 1 failed before and after (`test_a_chd_is_the_disc_its_bins_are`: chd-python is not installed in this `.venv`); PyPy 7.3.23: 107 passed before and after; 3 slow deselected | 2026-12-07 |
| Quick suite, PyPy and CPython | `pytest -q` | 104 passed | on base `03ac699`, 2026-11-19 |
| Slow: the System Card boot and a save state taken while the BIOS reads (`$PCE_SYSTEM_CARD`) | `pytest -q -m slow` | 2 passed | on base `03ac699`, 2026-11-19 |
| Six disc boots, 3,000 frames each (three Arcade Card discs, three CD-ROM²) | `scripts/cd_boot.py` (`--png-at 1000,2000,3000 --adpcm-writes 40`, `--arcade`) | the same drive commands and texts, ADPCM samples and pictures as before the base board's rewrite (every picture moved 8 dots left with the base board's display start); table in restart.md | on base `3318027`, 2026-11-19 (not rerun on `03ac699`, which no disc run reaches) |
| Arcade Card discs against Geargrafx (closed box) | m9-record.md, "Disc results" | 3 of 3 boot and match at the frames compared | 2026-11-09; stands by the identical pictures of 2026-11-19 (Geargrafx not rerun) |
| Slow, PyPy: the System Card boot, a save state while the BIOS reads, and the boot with `next_due` honoured against every cycle (700 frames, RUN at 450, frame by frame) | `PCE_SYSTEM_CARD=... pytest -q -m slow` | 3 passed (546 s; PyPy 7.3.20) | `a5ebf53`, 2026-12-04 |
| Socket 5, `CdUnit.next_due` honoured against every cycle: two disc openings, 1,500 frames each, RUN at 449; per frame the CRCs of every bus cycle, every interrupt-line change, the picture's 9-bit rows and the mixed audio | `scripts/next_due_check.py DISC.chd --frames 1500 --press-run-at 449 [--arcade] [--every-cycle]`, then `cmp` | identical: Ryuuko no Ken (Japan) (FACT) with the Arcade Card, Insanity (USA) (Unl) (CHDs made with chdman 0.285 from the Redump images; the Super CD-ROM² System v3.0 card, SHA-1 `79f5ff55…`). The quick test's three seeded answers (one cycle late; ADPCM left out; DMA left out) each fail it. Execution fidelity only, not hardware | `a5ebf53`, 2026-12-04 |
| Subchannel Q stream | | not built | |
