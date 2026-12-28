"""cocotb tests for rtl/dmem.sv, the data memory.

Writes happen on the rising clock edge, reads are combinational. The tests
drive and sample on the falling edge. funct3 gives the size, as in the
instruction. The lowest address is the lowest byte (little-endian).
"""
import random
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer

B, H, W, BU, HU = 0b000, 0b001, 0b010, 0b100, 0b101


async def start(dut):
    dut.mem_write.value = 0
    dut.mem_read.value = 0
    dut.addr.value = 0
    dut.wr_data.value = 0
    dut.funct3.value = W
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)


async def store(dut, size, addr, data):
    dut.mem_write.value = 1
    dut.funct3.value = size
    dut.addr.value = addr
    dut.wr_data.value = data
    await FallingEdge(dut.clk)
    dut.mem_write.value = 0


async def check_load(dut, name, size, addr, want):
    dut.mem_read.value = 1
    dut.funct3.value = size
    dut.addr.value = addr
    await Timer(1, unit="ns")
    got = int(dut.rd_data.value)
    dut.mem_read.value = 0
    await FallingEdge(dut.clk)  # line up with the clock again, so the next store is not missed
    assert got == want, f"{name} at {addr:#x}: expected {want:#010x}, got {got:#010x}"


@cocotb.test()
async def test_word(dut):
    """sw and lw, and mem_write = 0 must not write."""
    await start(dut)
    await store(dut, W, 0x100, 0x1234_5678)
    await store(dut, W, 0x104, 0xDEAD_BEEF)
    await check_load(dut, "lw", W, 0x100, 0x1234_5678)
    await check_load(dut, "lw", W, 0x104, 0xDEAD_BEEF)

    dut.addr.value = 0x100
    dut.wr_data.value = 0xFFFF_FFFF
    await FallingEdge(dut.clk)
    await check_load(dut, "lw after mem_write=0", W, 0x100, 0x1234_5678)


@cocotb.test()
async def test_store_byte(dut):
    """sb changes one byte and keeps the other three."""
    await start(dut)
    for addr, want in [
        (0x100, 0xFFFF_FF12),
        (0x101, 0xFFFF_12FF),
        (0x102, 0xFF12_FFFF),
        (0x103, 0x12FF_FFFF),
    ]:
        await store(dut, W, 0x100, 0xFFFF_FFFF)
        await store(dut, B, addr, 0xABCD_EF12)  # only the lowest byte is stored
        await check_load(dut, f"lw after sb to {addr:#x}", W, 0x100, want)


@cocotb.test()
async def test_store_half(dut):
    """sh changes two bytes and keeps the other two."""
    await start(dut)
    for addr, want in [(0x100, 0xFFFF_1234), (0x102, 0x1234_FFFF)]:
        await store(dut, W, 0x100, 0xFFFF_FFFF)
        await store(dut, H, addr, 0xABCD_1234)
        await check_load(dut, f"lw after sh to {addr:#x}", W, 0x100, want)


@cocotb.test()
async def test_load_byte(dut):
    """lb sign-extends, lbu fills with zeros."""
    await start(dut)
    await store(dut, W, 0x100, 0x80F0_7F01)
    for addr, signed, unsigned in [
        (0x100, 0x0000_0001, 0x01),
        (0x101, 0x0000_007F, 0x7F),
        (0x102, 0xFFFF_FFF0, 0xF0),
        (0x103, 0xFFFF_FF80, 0x80),
    ]:
        await check_load(dut, "lb", B, addr, signed)
        await check_load(dut, "lbu", BU, addr, unsigned)


@cocotb.test()
async def test_load_half(dut):
    """lh sign-extends, lhu fills with zeros."""
    await start(dut)
    await store(dut, W, 0x100, 0x8001_7FFF)
    for addr, signed, unsigned in [
        (0x100, 0x0000_7FFF, 0x7FFF),
        (0x102, 0xFFFF_8001, 0x8001),
    ]:
        await check_load(dut, "lh", H, addr, signed)
        await check_load(dut, "lhu", HU, addr, unsigned)


@cocotb.test()
async def test_random(dut):
    await start(dut)
    model = bytearray(64)
    for addr in range(0, 64, 4):          # start both from all zeros
        await store(dut, W, addr, 0)

    for _ in range(2000):
        size, n = random.choice([(B, 1), (H, 2), (W, 4)])   # n = how many bytes
        addr = random.randrange(0, 64, n)
        if random.random() < 0.5:
            data = random.randrange(1 << 32)
            await store(dut, size, addr, data)
            model[addr:addr + n] = (data % (1 << 8 * n)).to_bytes(n, "little")
        else:
            raw = model[addr:addr + n]
            signed = int.from_bytes(raw, "little", signed=True) & 0xFFFF_FFFF
            await check_load(dut, f"load {n} bytes", size, addr, signed)
            if n < 4:
                unsigned = int.from_bytes(raw, "little")
                await check_load(dut, f"load {n} bytes unsigned", size | 0b100, addr, unsigned)
