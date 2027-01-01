"""Reads the core's commit log: what each finished instruction did.

The core reports this on its commit_* outputs. Tests use only these outputs,
so they work on both the single-cycle and the pipelining core.
"""

from dataclasses import dataclass

from cocotb.triggers import FallingEdge, ReadOnly


class NotFinished(AssertionError):
    """The program never reached its end. `log` holds what was committed."""

    def __init__(self, message, log):
        super().__init__(message)
        self.log = log


@dataclass
class Commit:
    pc: int
    instr: int
    rd: int | None        # None if the instruction did not write a register
    rd_data: int | None
    mem_addr: int | None = None    # None if the instruction is not a store
    mem_data: int | None = None    # only the bytes that are stored: 1, 2 or 4

    def __str__(self):
        text = f"pc={self.pc:08x} instr={self.instr:08x}"
        if self.rd is not None:
            text += f"  x{self.rd} = {self.rd_data:08x}"
        if self.mem_addr is not None:
            text += f"  mem[{self.mem_addr:08x}] = {self.mem_data:08x}"
        return text


def stored_bytes(instr, value):
    """The part of value that a store writes: sb 1 byte, sh 2 bytes, sw 4 bytes."""
    size = 1 << (instr >> 12 & 0b011)
    return value & ((1 << (8 * size)) - 1)


async def collect_commits(dut, max_cycles=10000, count=None):
    """Record commits until an instruction jumps to itself, or only the first
    `count` commits. Call it right after releasing reset, on a falling clock edge."""
    log = []
    for _ in range(max_cycles):
        await ReadOnly()          # let the outputs settle
        if int(dut.commit_valid.value):
            wrote = int(dut.commit_rd_we.value)
            stored = int(dut.commit_mem_we.value)
            instr = int(dut.commit_instr.value)
            log.append(Commit(
                pc=int(dut.commit_pc.value),
                instr=instr,
                rd=int(dut.commit_rd_addr.value) if wrote else None,
                rd_data=int(dut.commit_rd_data.value) if wrote else None,
                mem_addr=int(dut.commit_mem_addr.value) if stored else None,
                mem_data=stored_bytes(instr, int(dut.commit_mem_data.value)) if stored else None,
            ))
            if len(log) == count:
                await FallingEdge(dut.clk)
                return log
            if len(log) > 1 and log[-1].pc == log[-2].pc:
                await FallingEdge(dut.clk)
                return log[:-1]
        await FallingEdge(dut.clk)
    raise NotFinished(f"not finished after {max_cycles} cycles, {len(log)} instructions committed", log)
