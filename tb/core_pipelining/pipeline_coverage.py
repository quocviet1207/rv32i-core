"""Functional coverage of the pipelining core: which situations did the tests reach?

The model tests say whether the results are right. Coverage says what was tested.
Every situation we care about is a bin. All bins are listed up front, so the ones
that were never reached (the holes) show up in the report.

Each clock cycle, the monitor looks at the instruction in every stage and works out
the situation by itself. It does not use the core's own forwarding or stall signals,
because a bug there would also make the coverage wrong.
"""

from collections import Counter

from cocotb.triggers import FallingEdge, ReadOnly

from riscv_model import AUIPC, BRANCH, I_TYPE, JAL, JALR, LOAD, LUI, R_TYPE, STORE

R_NAMES = ["add", "sll", "slt", "sltu", "xor", "srl", "or", "and"]
I_NAMES = ["addi", "slli", "slti", "sltiu", "xori", "srli", "ori", "andi"]
LOADS = {0: "lb", 1: "lh", 2: "lw", 4: "lbu", 5: "lhu"}
STORES = {0: "sb", 1: "sh", 2: "sw"}
BRANCHES = {0: "beq", 1: "bne", 4: "blt", 5: "bge", 6: "bltu", 7: "bgeu"}
SIZES = {"b": 1, "h": 2, "w": 4}

# The instruction types that read each source register, and what they use it for
RS1_USERS = {R_TYPE: "reg op", I_TYPE: "imm op", LOAD: "load address", STORE: "store address",
             BRANCH: "branch", JALR: "jalr"}
RS2_USERS = {R_TYPE: "reg op", STORE: "store data", BRANCH: "branch"}
USES = [f"rs1, {use}" for use in RS1_USERS.values()] + [f"rs2, {use}" for use in RS2_USERS.values()]


def name_of(instr):
    """The instruction's name, such as "sub"."""
    opcode, funct3, bit30 = instr & 0x7F, instr >> 12 & 7, instr >> 30 & 1
    if opcode == R_TYPE:
        return {(0, 1): "sub", (5, 1): "sra"}.get((funct3, bit30), R_NAMES[funct3])
    if opcode == I_TYPE:
        return "srai" if funct3 == 5 and bit30 else I_NAMES[funct3]
    if opcode in (LOAD, STORE, BRANCH):
        return {LOAD: LOADS, STORE: STORES, BRANCH: BRANCHES}[opcode][funct3]
    return {LUI: "lui", AUIPC: "auipc", JAL: "jal", JALR: "jalr"}[opcode]


def sources(instr):
    """The registers an instruction really reads: a list of (register, use)."""
    opcode = instr & 0x7F
    result = []
    if opcode in RS1_USERS:
        result.append((instr >> 15 & 31, f"rs1, {RS1_USERS[opcode]}"))
    if opcode in RS2_USERS:
        result.append((instr >> 20 & 31, f"rs2, {RS2_USERS[opcode]}"))
    return result


def written(instr):
    """The register an instruction writes, or None. This includes x0."""
    return None if instr is None or instr & 0x7F in (STORE, BRANCH) else instr >> 7 & 31


def is_load(instr):
    return instr is not None and instr & 0x7F == LOAD


def all_bins():
    """Every bin, as (group, bin)."""
    bins = []

    def group(name, names):
        bins.extend((name, n) for n in names)

    names = (R_NAMES + ["sub", "sra"] + I_NAMES + ["srai"] + list(LOADS.values())
             + list(STORES.values()) + list(BRANCHES.values()) + ["lui", "auipc", "jal", "jalr"])
    group("instruction", names)
    for path in ("MEM to EX", "WB to EX", "WB to ID"):
        group(f"forward {path}", USES)
    group("forward, special", ["MEM and WB both match rs1", "MEM and WB both match rs2",
                               "rs1 from MEM, rs2 from WB", "rs1 from WB, rs2 from MEM",
                               "x0 written in MEM, read in EX", "x0 written in WB, read in EX"])
    group("load-use stall", USES)
    group("load-use stall, special", ["both rs1 and rs2", "load into x0, no stall"])
    group("branch", [f"{b} {t}" for b in BRANCHES.values() for t in ("taken", "not taken")])
    group("branch direction", ["taken forward", "taken backward"])
    group("flush", ["by jal", "by jalr", "by a branch", "kills a load", "kills a store",
                    "kills a branch or jump", "by a branch that waited for a load",
                    "by a jalr that waited for a load"])
    group("jalr target", ["even", "odd, bit 0 cleared"])
    group("memory access", [f"{op}, byte {byte}" for op in [*LOADS.values(), *STORES.values()]
                            for byte in range(0, 4, SIZES[op[1]])])
    group("memory order", ["load right after a store to the same word"])
    return bins


class PipelineCoverage:
    def __init__(self):
        self.bins = all_bins()
        self.hits = {"directed": Counter(), "random": Counter()}

    async def monitor(self, dut, kind):
        """Watch every cycle until the test ends. kind: "directed" or "random"."""
        hits = self.hits[kind]
        known = set(self.bins)
        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            if int(dut.rst.value):
                continue
            for item in self.situations(dut):
                assert item in known, f"{item} is not in all_bins()"
                hits[item] += 1

    def situations(self, dut):
        """The bins that this cycle hits."""
        def stage(name):
            """The instruction in a stage, or None for a bubble."""
            if int(getattr(dut, f"valid_{name}").value):
                return int(getattr(dut, f"instr_{name}").value)
            return None

        in_id, in_ex, in_mem, in_wb = stage("id"), stage("ex"), stage("mem"), stage("wb")
        rd_ex, rd_mem, rd_wb = written(in_ex), written(in_mem), written(in_wb)
        stall = False
        flush = False

        # A load in EX, and the instruction behind it
        if is_load(in_ex) and in_id is not None:
            uses = [use for reg, use in sources(in_id) if reg == rd_ex]
            if rd_ex == 0:
                if uses:
                    yield "load-use stall, special", "load into x0, no stall"
            else:
                stall = bool(uses)
                for use in uses:
                    yield "load-use stall", use
                if len(uses) == 2:
                    yield "load-use stall, special", "both rs1 and rs2"

        if in_ex is not None:
            # Where do its source registers come from?
            path = {}
            for reg, use in sources(in_ex):
                port = use[:3]                                    # "rs1" or "rs2"
                if reg == 0:
                    if rd_mem == 0:
                        yield "forward, special", "x0 written in MEM, read in EX"
                    if rd_wb == 0:
                        yield "forward, special", "x0 written in WB, read in EX"
                elif reg == rd_mem:
                    path[port] = "MEM"
                    yield "forward MEM to EX", use
                    if reg == rd_wb:
                        yield "forward, special", f"MEM and WB both match {port}"
                elif reg == rd_wb:
                    path[port] = "WB"
                    yield "forward WB to EX", use
            if sorted(path.values()) == ["MEM", "WB"]:
                yield "forward, special", f"rs1 from {path['rs1']}, rs2 from {path['rs2']}"

            # Jumps and branches
            opcode = in_ex & 0x7F
            waited = (in_mem is None and is_load(in_wb) and rd_wb != 0
                      and rd_wb in [reg for reg, _ in sources(in_ex)])
            if opcode == BRANCH:
                flush = bool(int(dut.taken.value))
                yield "branch", f"{name_of(in_ex)} {'taken' if flush else 'not taken'}"
                if flush:
                    yield "branch direction", "taken backward" if in_ex >> 31 else "taken forward"
                    yield "flush", "by a branch"
                    if waited:
                        yield "flush", "by a branch that waited for a load"
            elif opcode in (JAL, JALR):
                flush = True
                yield "flush", f"by {name_of(in_ex)}"
                if opcode == JALR:
                    odd = int(dut.alu_result.value) & 1
                    yield "jalr target", "odd, bit 0 cleared" if odd else "even"
                    if waited:
                        yield "flush", "by a jalr that waited for a load"
            if flush and in_id is not None:
                killed = in_id & 0x7F
                if killed == LOAD:
                    yield "flush", "kills a load"
                elif killed == STORE:
                    yield "flush", "kills a store"
                elif killed in (BRANCH, JAL, JALR):
                    yield "flush", "kills a branch or jump"

        # An instruction that leaves ID while the writer is in WB
        if in_id is not None and not stall and not flush:
            for reg, use in sources(in_id):
                if reg != 0 and reg == rd_wb and reg not in (rd_ex, rd_mem):
                    yield "forward WB to ID", use

        # Count each instruction once, when it finishes
        if in_wb is not None:
            name = name_of(in_wb)
            yield "instruction", name
            if in_wb & 0x7F in (LOAD, STORE):
                address = int(dut.alu_result_wb.value)
                yield "memory access", f"{name}, byte {address % 4}"
            if in_wb & 0x7F == STORE and is_load(in_mem):
                if int(dut.alu_result_mem.value) // 4 == int(dut.alu_result_wb.value) // 4:
                    yield "memory order", "load right after a store to the same word"

    def report(self):
        """A text table: every group, then every hole."""
        directed, random = self.hits["directed"], self.hits["random"]
        groups = list(dict.fromkeys(group for group, _ in self.bins))
        lines = [f"{'group':<26}{'bins':>5}{'directed':>10}{'random':>8}{'total':>7}"]

        def row(name, bins):
            counts = [sum(1 for b in bins if b in directed), sum(1 for b in bins if b in random),
                      sum(1 for b in bins if b in directed or b in random)]
            lines.append(f"{name:<26}{len(bins):>5}{counts[0]:>10}{counts[1]:>8}{counts[2]:>7}")
            return counts[2]

        for group in groups:
            row(group, [b for b in self.bins if b[0] == group])
        reached = row("ALL", self.bins)
        lines.append(f"Functional coverage: {reached} of {len(self.bins)} bins, "
                     f"{100 * reached / len(self.bins):.1f}%")
        for title, missing in [
            ("Holes (never reached)", [b for b in self.bins if b not in directed and b not in random]),
            ("Reached only by directed tests", [b for b in self.bins if b in directed and b not in random]),
            ("Reached only by random tests", [b for b in self.bins if b not in directed and b in random]),
        ]:
            lines.append(f"{title}: {len(missing)}")
            lines += [f"  {group}: {name}" for group, name in missing]
        return "\n".join(lines)
