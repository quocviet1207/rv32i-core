"""Makes random RV32I programs for testing a core.

The same seed always gives the same program, so every failure can be repeated.

The instructions are random, but the program must still be legal and must end:
  - Loads and stores use aligned addresses inside the 4 KB data memory.
  - Jumps and branches go forward. Only loops go back, and they count down to 0.
  - The last instruction jumps to itself, like in the other programs.

To hit many hazards, most source registers are ones that were written just before.

A program is a list of blocks. A block is one instruction, or a few that belong together,
such as "make an address, then load from it" or a whole loop. Jumps go only to the start of a block,
so they never skip half of one.
"""

import random

from riscv_model import AUIPC, BRANCH, I_TYPE, JAL, JALR, LOAD, LUI, R_TYPE, STORE

BASE = 30            # x30 always holds 2048, the middle of the data memory
COUNTER = 31         # x31 counts down in loops
# Random instructions never write x30 and x31.

INTERESTING = [0, 1, -1, 2, 31, 32, 2047, -2048]    # values that often reveal bugs


# ---- Encoding: the fields of an instruction -> 32 bits ----

def r_type(funct7, rs2, rs1, funct3, rd, opcode):
    return funct7 << 25 | rs2 << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | opcode


def i_type(imm, rs1, funct3, rd, opcode):
    return (imm & 0xFFF) << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | opcode


def s_type(imm, rs2, rs1, funct3):
    return r_type(imm >> 5 & 0x7F, rs2, rs1, funct3, imm & 0x1F, STORE)


def b_type(offset, rs2, rs1, funct3):
    high = (offset >> 12 & 1) << 6 | offset >> 5 & 0x3F      # imm[12], imm[10:5]
    low = (offset >> 1 & 0xF) << 1 | offset >> 11 & 1        # imm[4:1], imm[11]
    return r_type(high, rs2, rs1, funct3, low, BRANCH)


def u_type(upper20, rd, opcode):
    return (upper20 & 0xFFFFF) << 12 | rd << 7 | opcode


def jal(offset, rd):
    imm = ((offset >> 20 & 1) << 19 | (offset >> 1 & 0x3FF) << 9
           | (offset >> 11 & 1) << 8 | offset >> 12 & 0xFF)
    return u_type(imm, rd, JAL)


def addi(rd, rs1, imm):
    return i_type(imm, rs1, 0b000, rd, I_TYPE)


# ---- The generator ----

class Jump:
    """A block whose code depends on how far away its target is."""

    def __init__(self, size, skip, encode):
        self.size = size          # number of instructions
        self.skip = skip          # how many blocks forward it goes (1 = the next block)
        self.encode = encode      # function: byte offset to the target -> instructions


class ProgramGenerator:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.recent = [1, 2, 3]                # the last registers written, newest last
        self.block_types = [                   # (how often, function)
            (30, self.alu_reg),
            (20, self.alu_imm),
            (6, self.upper),
            (16, self.load),
            (10, self.store),
            (5, self.computed_address),
            (3, self.pointer),
            (14, self.branch),
            (3, self.jump),
            (3, self.jump_register),
            (3, self.loop),
        ]

    # Choosing registers and numbers

    def source(self):
        """A register to read: usually one written by the last 3 instructions."""
        if self.rng.random() < 0.7:
            return self.rng.choice(self.recent)
        return self.rng.randrange(32)

    def dest(self, allow_x0=True):
        """A register to write: sometimes x0, sometimes one that was just written."""
        pick = self.rng.random()
        if pick < 0.05 and allow_x0:
            rd = 0
        elif pick < 0.25:
            rd = self.rng.choice(self.recent)
            if rd == 0 and not allow_x0:
                rd = 1
        else:
            rd = self.rng.randrange(1, 30)
        self.recent = self.recent[1:] + [rd]
        return rd

    def small_number(self):
        """A 12-bit immediate."""
        if self.rng.random() < 0.3:
            return self.rng.choice(INTERESTING)
        return self.rng.randrange(-2048, 2048)

    def base_offset(self, size):
        """An aligned offset from x30. Half are close together, so loads often read
        something that was stored."""
        low, high = (0, 32) if self.rng.random() < 0.5 else (-2048, 2048)
        return self.rng.randrange(low, high, size)

    def load_kind(self):
        """(funct3, size in bytes) of lb, lh, lw, lbu or lhu."""
        return self.rng.choice([(0b000, 1), (0b001, 2), (0b010, 4), (0b100, 1), (0b101, 2)])

    # Blocks: each function returns a list of instructions, or a Jump.
    # Sources are picked before the destination, which changes the recent list.

    def alu_reg(self):
        funct3 = self.rng.randrange(8)
        can_use_bit30 = funct3 in (0b000, 0b101)          # sub, sra
        funct7 = self.rng.choice([0, 0b0100000]) if can_use_bit30 else 0
        rs1, rs2 = self.source(), self.source()
        return [r_type(funct7, rs2, rs1, funct3, self.dest(), R_TYPE)]

    def alu_imm(self):
        funct3 = self.rng.randrange(8)
        imm = self.small_number()
        if funct3 == 0b001:                                # slli
            imm = self.rng.randrange(32)
        if funct3 == 0b101:                                # srli, srai
            imm = self.rng.randrange(32) | self.rng.choice([0, 0x400])
        rs1 = self.source()
        return [i_type(imm, rs1, funct3, self.dest(), I_TYPE)]

    def upper(self):
        opcode = self.rng.choice([LUI, AUIPC])
        return [u_type(self.rng.getrandbits(20), self.dest(), opcode)]

    def load(self):
        funct3, size = self.load_kind()
        return [i_type(self.base_offset(size), BASE, funct3, self.dest(), LOAD)]

    def store(self):
        funct3 = self.rng.randrange(3)                     # sb, sh, sw
        return [s_type(self.base_offset(1 << funct3), self.source(), BASE, funct3)]

    def computed_address(self):
        """Make an address from a random value, then use it right away."""
        value = self.source()
        addr = self.dest()
        make = i_type(0x3FC, value, 0b111, addr, I_TYPE)   # andi: 0 to 1020, aligned
        if self.rng.random() < 0.5:
            funct3, size = self.load_kind()
            offset = self.rng.randrange(0, 2048, size)
            return [make, i_type(offset, addr, funct3, self.dest(), LOAD)]
        funct3 = self.rng.randrange(3)
        offset = self.rng.randrange(0, 2048, 1 << funct3)
        return [make, s_type(offset, self.source(), addr, funct3)]

    def pointer(self):
        """Save an address in memory, load it back, and load from it right away."""
        place = self.base_offset(4)
        addr = self.dest()
        code = [addi(addr, 0, self.rng.randrange(0, 2048, 4)),
                s_type(place, addr, BASE, 0b010)]          # sw
        loaded = self.dest()
        code.append(i_type(place, BASE, 0b010, loaded, LOAD))
        funct3, _ = self.load_kind()
        code.append(i_type(0, loaded, funct3, self.dest(), LOAD))
        return code

    def branch(self):
        funct3 = self.rng.choice([0b000, 0b001, 0b100, 0b101, 0b110, 0b111])
        rs1, rs2 = self.source(), self.source()
        return Jump(1, self.rng.randint(1, 4), lambda offset: [b_type(offset, rs2, rs1, funct3)])

    def jump(self):
        rd = self.dest()
        return Jump(1, self.rng.randint(1, 4), lambda offset: [jal(offset, rd)])

    def jump_register(self):
        """auipc gets the PC, then jalr adds the offset. An odd target must lose bit 0."""
        addr = self.dest(allow_x0=False)       # with x0, jalr could jump backward
        rd = self.dest()
        odd = self.rng.randrange(2)
        return Jump(2, self.rng.randint(1, 4), lambda offset: [
            u_type(0, addr, AUIPC),
            i_type(offset + odd, addr, 0b000, rd, JALR)])

    def loop(self):
        """Run a few blocks 2 to 5 times. No loop inside a loop: there is one counter."""
        start = addi(COUNTER, 0, self.rng.randint(2, 5))
        body = self.sequence(self.rng.randint(2, 8), loops=False)
        body.append(addi(COUNTER, COUNTER, -1))
        back = b_type(-4 * len(body), 0, COUNTER, 0b001)   # bne x31, x0, start of the body
        return [start] + body + [back]

    def sequence(self, count, loops=True):
        """`count` random blocks, joined. Jumps stay inside or go to the end, so
        nothing can jump into the middle of a loop."""
        types = [t for t in self.block_types if loops or t[1] != self.loop]
        weights = [weight for weight, _ in types]
        functions = [function for _, function in types]
        blocks = [f() for f in self.rng.choices(functions, weights, k=count)]

        starts = [0]                                       # the address of every block
        for block in blocks:
            size = block.size if isinstance(block, Jump) else len(block)
            starts.append(starts[-1] + 4 * size)

        code = []
        for i, block in enumerate(blocks):
            if isinstance(block, Jump):
                target = starts[min(i + block.skip, count)]
                code += block.encode(target - starts[i])
            else:
                code += block
        return code

    def program(self, blocks):
        """The whole program, as bytes."""
        # Give every register a value, and point x30 at the middle of the memory.
        code = []
        for reg in range(1, 30):
            if self.rng.random() < 0.5:
                code.append(addi(reg, 0, self.small_number()))
            else:
                code.append(u_type(self.rng.getrandbits(20), reg, LUI))
        code += [addi(BASE, 0, 2047), addi(BASE, BASE, 1), addi(COUNTER, 0, 0)]

        code += self.sequence(blocks)
        code.append(jal(0, 0))                             # jump to itself: finished
        return b"".join(word.to_bytes(4, "little") for word in code)


def random_program(seed, blocks=100):
    return ProgramGenerator(seed).program(blocks)
