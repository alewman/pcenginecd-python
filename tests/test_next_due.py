# SPDX-License-Identifier: MIT
"""Socket 5's `next_due` (pcengine-python docs/sockets.md): the CD unit answers its soonest event
and the board leaves it alone until then. A run with the answer honoured must be bus-, interrupt-
and audio-identical to one caught up every cycle (the answer replaced by None).

The quick test drives the drive, the CD-to-ADPCM DMA, ADPCM playback with its half and end
interrupts, CD-DA with the fader, and long waits with no access at all, from a scripted CPU on
the real board; `test_boot_slow.py` and `scripts/next_due_check.py` do the same with the System
Card (bring-your-own) and a disc's opening."""

import importlib.util
import os
from pathlib import Path

import pytest
from discs import disc_audio_then_data
from helpers import Host, ScriptedCpu
from pcengine_python import pads
from test_adpcm import load, start
from test_board import CD, card_image

from pcenginecd_python import PcEngineCd
from pcenginecd_python.disc import to_bcd


class LoggingCpu(ScriptedCpu):
    """Records every change of the interrupt lines with the board clock it reached the CPU at."""

    def __init__(self, board, log: list) -> None:
        self.log = log
        super().__init__(board)

    def set_irq_lines(self, irq1: bool, irq2: bool, tiq: bool) -> None:
        super().set_irq_lines(irq1, irq2, tiq)
        self.log.append((self.board.mclk, "lines", self.lines))


class BoardHost(Host):
    """`Host` through the board: every register access is a CPU cycle, every wait is idle
    cycles, so the board (not the test) decides when the unit is caught up."""

    def __init__(self, cd: PcEngineCd, cpu: ScriptedCpu, log: list) -> None:
        super().__init__(cd.unit)
        self.board, self.cpu, self.log = cd.board, cpu, log

    def r(self, reg: int) -> int:
        value = self.cpu.read(CD + reg)
        self.log.append((self.board.mclk, "R", reg, value, self.cpu.lines))
        return value

    def w(self, reg: int, value: int) -> None:
        self.cpu.write(CD + reg, value)
        self.log.append((self.board.mclk, "W", reg, value, self.cpu.lines))

    def advance(self, clocks: int) -> None:
        self.cpu.idle(max(1, clocks // 12))
        self.log.append((self.board.mclk, "I", self.cpu.lines))


def _run(honoured: bool):
    cd = PcEngineCd(card_image(), disc_audio_then_data(40, 20))
    if not honoured:
        cd.unit.next_due = lambda: None  # every cycle, as before the socket method
    log: list = []
    cpu = LoggingCpu(cd.board, log)
    h = BoardHost(cd, cpu, log)
    audio = cd.board.take_audio()  # the CD-DA and ADPCM streams start here
    h.w(2, 0x7C)  # every IRQ2 source the unit has
    # READ two sectors of the data track into ADPCM RAM by DMA (AD_TRANS)
    h.w(8, 0x00)
    h.w(9, 0x20)
    h.w(0x0D, 0x03)
    h.command([8, 0, 0, 40, 2, 0])
    h.w(0x0B, 0x02)
    h.wait(0xD8)
    h.w(0x0B, 0x00)
    log.append(("finish", h.finish()))
    # ADPCM: a short buffer played to its end (half and end flags, IRQ2) with no access at all
    h.w(2, 0x08)  # the ADPCM end alone, so its rise is seen on the line
    load(h, 0x0100, bytes(range(0x11, 0x91)))
    start(h, 0x0100, 0x80, rate=0x0E)
    h.advance(3_000_000)
    log.append(("adpcm", h.r(0x0C), h.r(3)))
    audio += cd.board.take_audio()
    # CD-DA: play track 1, fade it out, poll now and then
    h.w(2, 0x70)
    h.command([0xD8, 1, to_bcd(1), 0, 0, 0, 0, 0, 0, 0x80])
    log.append(("finish", h.finish()))
    h.w(0x0F, 0x0C)
    for _ in range(20):
        h.advance(200_000)
        h.w(5, 0)
        log.append(("sample", h.r(5), h.r(6), h.r(3)))
        audio += cd.board.take_audio()
    return log, audio, cd.board.irq2.sources, cd.board.mclk


def test_next_due_names_the_units_soonest_event_and_never_when_none():
    cd = PcEngineCd(card_image(), disc_audio_then_data(40, 20))
    assert cd.unit.next_due() == 1 << 62  # NEVER: nothing scheduled at power-on
    cpu = ScriptedCpu(cd.board)
    cpu.write(CD + 0, 0)  # select: the command phase is scheduled
    assert cd.unit.next_due() == cd.unit._soonest() > cd.board.mclk


def test_a_run_with_next_due_honoured_is_identical_to_one_caught_up_every_cycle():
    every = _run(honoured=False)
    honoured = _run(honoured=True)
    assert any(e[2][1] for e in every[0] if e[1] == "lines")  # IRQ2 was raised
    assert any(left or right for left, right in every[1])  # the case has sound
    assert honoured[1] == every[1]
    assert honoured[0] == every[0]
    assert honoured[2:] == every[2:]


BIOS = Path(os.environ.get("PCE_SYSTEM_CARD", "/nonexistent/syscard3.pce"))


@pytest.mark.slow
@pytest.mark.skipif(not BIOS.exists(), reason="PCE_SYSTEM_CARD not set")
def test_the_system_card_boot_is_identical_with_next_due_honoured():
    """The real System Card (bring-your-own) on a synthetic disc, through RUN and the BIOS's own
    reads: frame by frame, every bus cycle, interrupt-line change, picture and audio sample."""
    spec = importlib.util.spec_from_file_location(
        "next_due_check", Path(__file__).parents[1] / "scripts" / "next_due_check.py"
    )
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)

    def run(every_cycle: bool):
        pad = pads.Pad2()
        cd = PcEngineCd(BIOS, disc_audio_then_data(40, 400), pad=pad)
        return list(check.digests(cd, pad, 700, every_cycle=every_cycle, press_run_at=450))

    assert run(every_cycle=True) == run(every_cycle=False)
