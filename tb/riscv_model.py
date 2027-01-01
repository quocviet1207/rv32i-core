"""A simple RV32I simulator, used as the reference model for the core.

Written from the RISC-V spec, not from the RTL, so it does not copy RTL bugs.
Registers are kept as unsigned 32-bit numbers (0 to 0xFFFFFFFF), like in hardware.
"""

from commit_log import Commit, stored_bytes

MASK = 0xFFFF_FFFF
MEM_SIZE = 4096          # data memory, in bytes

# Opcodes: instr[6:0]
R_TYPE = 0b0110011       # add, sub, and, ...
I_TYPE = 0b0010011       # addi, andi, slli, ...
LOAD   = 0b0000011       # lb, lh, lw, lbu, lhu
STORE  = 0b0100011       # sb, sh, sw
LUI    = 0b0110111
AUIPC  = 0b0010111
JAL    = 0b1101111
JALR   = 0b1100111
BRANCH = 0b1100011       # beq, bne, blt, bge, bltu, bgeu
FENCE  = 0b0001111       # fence


def sign_extend(value, bits):
    """Read the lowest `bits` bits of value as a signed number."""
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value


def bits(instr, high, low):
    """instr[high:low], like in SystemVerilog."""
    return (instr >> low) & ((1 << (high - low + 1)) - 1)


def imm_u(instr):
    """lui, auipc: the upper 20 bits, and the lower 12 are 0."""
    return instr & 0xFFFF_F000


def imm_s(instr):
    """Stores: 12 bits, in two parts."""
    imm = (
        bits(instr, 31, 25) << 5      # imm[11:5] = instr[31:25]
        | bits(instr, 11, 7) << 0    # imm[4:0]  = instr[11:7]
    )
    return sign_extend(imm, 12)


def imm_j(instr):
    """jal: 21 bits, and bit 0 is always 0."""
    imm = (
        bits(instr, 31, 31) << 20        # imm[20]    = instr[31]
        | bits(instr, 19, 12) << 12      # imm[19:12] = instr[19:12]
        | bits(instr, 20, 20) << 11      # imm[11]    = instr[20]
        | bits(instr, 30, 21) << 1       # imm[10:1]  = instr[30:21]
    )
    return sign_extend(imm, 21)


def imm_b(instr):
    """Branches: 13 bits, and bit 0 is always 0."""
    imm = (
        bits(instr, 31, 31) << 12        # imm[12]    = instr[31]
        | bits(instr, 7, 7) << 11        # imm[11]    = instr[7]
        | bits(instr, 30, 25) << 5    # imm[10:5]  = instr[30:25]
        | bits(instr, 11, 8) << 1    # imm[4:1]   = instr[11:8]
    )
    return sign_extend(imm, 13)


def branch_taken(funct3, a, b):
    """Is the branch taken? a and b are unsigned 32-bit numbers."""
    sa = sign_extend(a, 32)              # the same bits, read as signed
    sb = sign_extend(b, 32)
    if funct3 == 0b000: return a == b    # beq
    if funct3 == 0b001: return a != b      # bne
    if funct3 == 0b100: return sa < sb      # blt
    if funct3 == 0b101: return sa >= sb      # bge
    if funct3 == 0b110: return a < b      # bltu
    if funct3 == 0b111: return a >= b      # bgeu
    raise ValueError(f"unknown branch funct3 {funct3:03b}")


def alu_model(funct3, bit30, a, b):
    """The 10 math operations. a and b are unsigned 32-bit numbers."""
    shamt = b % 32
    if funct3 == 0b000: return a - b if bit30 else a + b                         # sub, add
    if funct3 == 0b001: return a << shamt                                        # sll
    if funct3 == 0b010: return int(sign_extend(a, 32) < sign_extend(b, 32))      # slt
    if funct3 == 0b011: return int(a < b)                                        # sltu
    if funct3 == 0b100: return a ^ b                                             # xor
    if funct3 == 0b101: return sign_extend(a, 32) >> shamt if bit30 else a >> shamt   # sra, srl
    if funct3 == 0b110: return a | b                                             # or
    return a & b                                                                 # and


class RiscvModel:
    def __init__(self, program):
        """program: the bytes of the machine code, starting at address 0."""
        self.program = program
        self.pc = 0
        self.regs = [0] * 32
        self.mem = bytearray(MEM_SIZE)   # one entry per byte

    def write_reg(self, rd, value):
        """Save a 32-bit value. Writes to x0 are ignored."""
        if rd != 0x0:
            self.regs[rd] = value & MASK

    def check_address(self, addr, size):
        """The core's memory is 4 KB, and only aligned addresses are supported."""
        if addr % size != 0 or addr + size > MEM_SIZE:
            raise ValueError(f"pc={self.pc:#x}: bad address {addr:#x} for {size} bytes")

    def read_mem(self, addr, size):
        """Read `size` bytes, starting at addr, as one unsigned number."""
        self.check_address(addr, size)
        return int.from_bytes(self.mem[addr : addr + size], "little")

    def write_mem(self, addr, size, value):
        """Store the lowest `size` bytes of value, starting at addr."""
        self.check_address(addr, size)
        lowest = value & ((1 << (8 * size)) - 1)
        self.mem[addr : addr + size] = lowest.to_bytes(size, "little")

    def step(self):
        """Run one instruction. Returns the Commit the core should report."""
        pc = self.pc

        # Fetch: 4 bytes, little-endian
        instr = int.from_bytes(self.program[pc : pc + 4], "little")

        # Decode: instr[high:low] is (instr >> low) & mask
        opcode = instr & 0x7F                # instr[6:0],   7 bits: mask 0x7F
        rd     = (instr >> 7) & 0x1F         # instr[11:7],  5 bits: mask 0x1F
        funct3 = (instr >> 12) & 0x7      # instr[14:12], 3 bits
        rs1    = (instr >> 15) & 0x1F      # instr[19:15], 5 bits
        rs2    = (instr >> 20) & 0x1F      # instr[24:20], 5 bits
        bit30  = (instr >> 30) & 0x1      # instr[30],    1 bit

        a = self.regs[rs1]
        b = self.regs[rs2]

        # Execute
        value = None                         # what to save in rd (None = nothing)
        mem_addr = mem_data = None           # what a store writes (None = not a store)
        next_pc = pc + 4

        if opcode == R_TYPE:
            value = alu_model(funct3, bit30, a, b)

        elif opcode == I_TYPE:
            imm = sign_extend(instr >> 20, 12) & MASK     # instr[31:20], 12 bits
            if funct3 != 0b101:              # only srli and srai use bit 30
                bit30 = 0
            value = alu_model(funct3, bit30, a, imm)

        elif opcode == LOAD:
            imm = sign_extend(instr >> 20, 12)
            addr = (a + imm) & MASK
            size = 1 << (funct3 & 0b011)     # 1, 2 or 4 bytes
            raw = self.read_mem(addr, size)
            if funct3 in (0b000, 0b001):     # lb, lh
                value = sign_extend(raw, size * 8)    # how many bits is `size` bytes?
            else:                            # lw, lbu, lhu
                value = raw

        elif opcode == STORE:
            imm = imm_s(instr)
            addr = (a + imm) & MASK
            size = 1 << (funct3 & 0b011)     # 1, 2 or 4 bytes
            self.write_mem(addr, size, b)
            mem_addr, mem_data = addr, stored_bytes(instr, b)

        elif opcode == LUI:
            value = imm_u(instr)

        elif opcode == AUIPC:
            value = pc + imm_u(instr)

        elif opcode == JAL:
            value = pc + 4
            next_pc = pc + imm_j(instr)

        elif opcode == JALR:
            imm = sign_extend(instr >> 20, 12)
            value = pc + 4
            next_pc = (a + imm) & ~1     # the spec clears bit 0

        elif opcode == BRANCH:
            if branch_taken(funct3, a, b):
                next_pc = pc + imm_b(instr)

        elif opcode == FENCE:
            pass                         # one core with simple memories: nothing to wait for

        else:
            raise NotImplementedError(f"pc={pc:#x}: opcode {opcode:07b} is not in the model yet")

        # Write back
        if value is not None:
            self.write_reg(rd, value)
        self.pc = next_pc & MASK

        wrote = value is not None and rd != 0
        return Commit(
            pc=pc,
            instr=instr,
            rd=rd if wrote else None,
            rd_data=self.regs[rd] if wrote else None,
            mem_addr=mem_addr,
            mem_data=mem_data,
        )
