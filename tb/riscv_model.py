"""A simple RV32I simulator, used as the reference model for the core.

Written from the RISC-V spec, not from the RTL, so it does not copy RTL bugs.
Registers are kept as unsigned 32-bit numbers (0 to 0xFFFFFFFF), like in hardware.
"""

from commit_log import Commit

MASK = 0xFFFF_FFFF

# Opcodes: instr[6:0]
R_TYPE = 0b0110011       # add, sub, and, ...
I_TYPE = 0b0010011       # addi, andi, slli, ...


def sign_extend(value, bits):
    """Read the lowest `bits` bits of value as a signed number."""
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value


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

    def write_reg(self, rd, value):
        """Save a 32-bit value. Writes to x0 are ignored."""
        if rd != 0x0:
            self.regs[rd] = value & MASK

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
        next_pc = pc + 4

        if opcode == R_TYPE:
            value = alu_model(funct3, bit30, a, b)

        elif opcode == I_TYPE:
            imm = sign_extend(instr >> 20, 12) & MASK     # instr[31:20], 12 bits
            if funct3 != 0b101:              # only srli and srai use bit 30
                bit30 = 0
            value = alu_model(funct3, bit30, a, imm)

        else:
            raise NotImplementedError(f"pc={pc:#x}: opcode {opcode:07b} is not in the model yet")

        # Write back
        if value is not None:
            self.write_reg(rd, value)
        self.pc = next_pc

        wrote = value is not None and rd != 0
        return Commit(
            pc=pc,
            instr=instr,
            rd=rd if wrote else None,
            rd_data=self.regs[rd] if wrote else None,
        )
