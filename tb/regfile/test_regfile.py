"""cocotb tests for rtl/regfile.sv.

Writes happen on the rising clock edge. Reads are combinational: the data
follows the address without waiting for a clock.

There is no reset, so a register holds an unknown value until it is written.
Always write a register before checking it (except x0, which is always 0).
"""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer


async def start(dut):
    """Start the clock with writes disabled. Returns at a falling edge."""
    dut.wr_en.value = 0
    dut.rs1_addr.value = 0
    dut.rs2_addr.value = 0
    dut.wr_addr.value = 0
    dut.wr_data.value = 0
    Clock(dut.clk, 10, unit="ns").start()
    await FallingEdge(dut.clk)


async def write(dut, addr, data, wr_en=1):
    """Drive one write cycle, then disable writes again."""
    dut.wr_en.value = wr_en
    dut.wr_addr.value = addr
    dut.wr_data.value = data
    await FallingEdge(dut.clk)  # the rising edge in between does the write
    dut.wr_en.value = 0


async def check_read(dut, addr1, expected1, addr2, expected2, what):
    """Read both ports at once and compare."""
    dut.rs1_addr.value = addr1
    dut.rs2_addr.value = addr2
    await Timer(1, unit="ns")  # let the combinational read settle
    for port, addr, expected, signal in (
        (1, addr1, expected1, dut.rs1_data),
        (2, addr2, expected2, dut.rs2_data),
    ):
        actual = int(signal.value)
        assert actual == expected, (
            f"{what}: port {port} x{addr} expected {expected:#010x}, got {actual:#010x}"
        )


@cocotb.test()
async def test_write_read(dut):
    await start(dut)
    await write(dut, 5, 0x1234_5678)
    await check_read(dut, 5, 0x1234_5678, 5, 0x1234_5678, "read back x5")


@cocotb.test()
async def test_x0(dut):
    await start(dut)
    await write(dut, 0, 0xFFFF_FFFF)
    await check_read(dut, 0, 0, 0, 0, "x0 stays 0")
    
@cocotb.test()
async def test_wr_en_low(dut):
    await start(dut)
    await write(dut, 5, 0xAAAA_AAAA)
    await write(dut, 5, 0xBBBB_BBBB, wr_en=0)
    await check_read(dut, 5, 0xAAAA_AAAA, 5, 0xAAAA_AAAA, "write disabled")

@cocotb.test()
async def test_all_regs(dut):
    await start(dut)
    for i in range(1, 32):          # x1 to x31
        await write(dut, i, i * 0x0101_0101)
    for i in range(1, 32):
        other = 32 - i                   # a different register on port 2
        await check_read(dut, i, i * 0x0101_0101, other, other * 0x0101_0101, "all registers")


@cocotb.test()
async def test_random_vs_model(dut):
    await start(dut)
    model = [0] * 32
    for i in range(1, 32):              # give every register a known value
        await write(dut, i, 0)

    for cycle in range(5000):
        wr_en = random.randint(0, 1)
        addr = random.randrange(32)     # 0 to 31
        data = random.getrandbits(32)
        await write(dut, addr, data, wr_en)

        # a write only counts when enabled, and never to x0
        if (wr_en) and (addr != 0):
            model[addr] = data
        

        r1 = random.choice([addr, random.randrange(32)])
        r2 = random.choice([addr, random.randrange(32)])
        await check_read(dut, r1, model[r1], r2, model[r2], f"cycle {cycle}")
