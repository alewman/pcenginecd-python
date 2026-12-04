#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Socket 5's `next_due` on a real boot: one line of digests per frame, for a run with the CD
unit's answer honoured or (`--every-cycle`) replaced by None, as before the socket method.

    nice -n 10 .venv-pypy/bin/python scripts/next_due_check.py DISC.cue --frames 1500 \
        --press-run-at 450 --out RUN.txt [--every-cycle] [--arcade] [--system-card PATH]

DISC is a `.cue`, a `.chd` (expanded once into `--scratch DIR`; remove it afterwards with
`scripts/scratch.py remove DIR`) or `none` (the System Card alone). The System Card is the
player's own image (`--system-card`, else `$PCE_SYSTEM_CARD`). Each line: frame, board clock, the
CRC-32 of every bus cycle of the frame (address, value, direction, master clock), of every change
of the interrupt lines (with its clock), of the finished picture's 9-bit rows and of the mixed
audio. Two runs are the same when the files are (`cmp`): bus-, interrupt-, picture- and
audio-identical, frame by frame.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import time
import zlib
from pathlib import Path

DEFAULT_CARD = os.environ.get("PCE_SYSTEM_CARD", "syscard3.pce")


def digests(cd, pad, frames: int, *, every_cycle: bool, press_run_at: int = 0, hold: int = 20):
    """Yield (frame, mclk, bus, lines, picture, audio) for each frame of `cd` (a `PcEngineCd`
    built with `pad`, a `pads.Pad2`, and not yet built into a system)."""
    from pcengine_python import pads

    board, unit = cd.board, cd.unit
    if every_cycle:
        unit.next_due = lambda: None
    crc = {"bus": 0, "lines": 0}
    read, write = board.read_byte, board.write_byte

    def traced_read(address: int) -> int:
        value = read(address)
        crc["bus"] = zlib.crc32(struct.pack("<IBBq", address, value, 0, board.mclk), crc["bus"])
        return value

    def traced_write(address: int, value: int) -> None:
        write(address, value)
        crc["bus"] = zlib.crc32(struct.pack("<IBBq", address, value, 1, board.mclk), crc["bus"])

    board.read_byte, board.write_byte = traced_read, traced_write  # before the core binds them
    system = cd.build()
    set_lines = system.cpu.set_irq_lines

    def traced_lines(irq1: bool, irq2: bool, tiq: bool) -> None:
        crc["lines"] = zlib.crc32(struct.pack("<3?q", irq1, irq2, tiq, board.mclk), crc["lines"])
        set_lines(irq1, irq2, tiq)

    system.cpu.set_irq_lines = traced_lines
    board.take_audio()  # the CD-DA and ADPCM streams start here
    for frame in range(1, frames + 1):
        if press_run_at and frame == press_run_at:
            pad.pressed |= pads.RUN
        if press_run_at and frame == press_run_at + hold:
            pad.pressed &= ~pads.RUN
        crc["bus"] = crc["lines"] = 0
        system.run_frame()
        rows = board.capture.last_frame.rows
        picture = 0
        for row in rows:
            picture = zlib.crc32(struct.pack(f"<{len(row)}H", *row), picture)
        audio = board.take_audio()
        sound = zlib.crc32(struct.pack(f"<{2 * len(audio)}h", *(v for s in audio for v in s)))
        yield frame, board.mclk, crc["bus"], crc["lines"], picture, sound


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("disc")
    ap.add_argument("--system-card", type=Path, default=Path(DEFAULT_CARD))
    ap.add_argument("--frames", type=int, default=600)
    ap.add_argument("--press-run-at", type=int, default=0)
    ap.add_argument("--every-cycle", action="store_true")
    ap.add_argument("--arcade", action="store_true")
    ap.add_argument("--scratch", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    from pcengine_python import pads

    from pcenginecd_python import Disc, PcEngineCd

    if a.disc == "none":
        disc = None
    elif a.disc.lower().endswith(".chd"):
        if a.scratch is None:
            ap.error(".chd needs --scratch")
        disc = Disc.from_chd(a.disc, a.scratch)
    else:
        disc = Disc.from_cue(a.disc)
    pad = pads.Pad2()
    cd = PcEngineCd(a.system_card, disc, pad=pad, arcade_card=a.arcade)
    began = time.monotonic()
    with a.out.open("w") as out:
        for line in digests(
            cd, pad, a.frames, every_cycle=a.every_cycle, press_run_at=a.press_run_at
        ):
            frame, mclk, *crcs = line
            out.write(f"{frame} {mclk} " + " ".join(f"{c:08x}" for c in crcs) + "\n")
            if line[0] % 100 == 0:
                out.flush()
                print(f"frame {line[0]} {time.monotonic() - began:.0f}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
