"""Reads the core's commit log: what each finished instruction did.

The core reports this on its commit_* outputs. Tests use only these outputs,
so the same tests will still work after the core becomes a pipeline.
"""

from dataclasses import dataclass

from cocotb.triggers import FallingEdge, ReadOnly


@dataclass
class Commit:
    pc: int
    instr: int
    rd: int | None        # None if the instruction did not write a register
    rd_data: int | None

    def __str__(self):
        text = f"pc={self.pc:08x} instr={self.instr:08x}"
        if self.rd is not None:
            text += f"  x{self.rd} = {self.rd_data:08x}"
        return text


async def collect_commits(dut, max_cycles=1000):
    """Record commits until an instruction jumps to itself. Call it right after
    releasing reset, on a falling clock edge."""
    log = []
    for _ in range(max_cycles):
        await ReadOnly()          # let the outputs settle
        if int(dut.commit_valid.value):
            wrote = int(dut.commit_rd_we.value)
            log.append(Commit(
                pc=int(dut.commit_pc.value),
                instr=int(dut.commit_instr.value),
                rd=int(dut.commit_rd_addr.value) if wrote else None,
                rd_data=int(dut.commit_rd_data.value) if wrote else None,
            ))
            if len(log) > 1 and log[-1].pc == log[-2].pc:
                await FallingEdge(dut.clk)
                return log[:-1]
        await FallingEdge(dut.clk)
    raise AssertionError(f"not finished after {max_cycles} cycles")
