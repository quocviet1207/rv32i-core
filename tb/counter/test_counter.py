"""cocotb tests for rtl/counter.sv.

Timing convention for the whole project: the DUT updates on the RISING edge, so
the testbench drives inputs and samples outputs on the FALLING edge. Everything
is stable there, so no test can race the DUT.
"""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge


async def start(dut):
    """Start the clock and reset. Returns at a falling edge with count == 0."""
    dut.rst.value = 1
    dut.en.value = 0
    Clock(dut.clk, 10, unit="ns").start()
    await tick(dut, 2)
    dut.rst.value = 0


async def tick(dut, n=1):
    """Let n rising edges happen, stopping at the falling edge after the last."""
    for _ in range(n):
        await FallingEdge(dut.clk)


def check(dut, expected, what):
    actual = int(dut.count.value)
    assert actual == expected, f"{what}: expected {expected}, got {actual}"


@cocotb.test()
async def test_counts_up(dut):
    await start(dut)
    dut.en.value = 1
    for expected in range(1, 11):
        await tick(dut)
        check(dut, expected, "counting")


@cocotb.test()
async def test_reset_beats_enable(dut):
    await start(dut)
    dut.en.value = 1
    await tick(dut, 5)  # move away from 0 first, or a missing reset goes unseen
    check(dut, 5, "before reset")
    dut.rst.value = 1  # en is still 1
    await tick(dut)
    check(dut, 0, "reset with en=1")


@cocotb.test()
async def test_hold(dut):
    await start(dut)
    # enable counting
    dut.en.value = 1
    # let 5 clock cycles pass
    await tick(dut,5)
    check(dut,5, "before hold")

    # set en to 0 --> hold count
    dut.en.value = 0
    # wait for 10 tick
    await tick(dut,10)
    # check if count is still 5
    check(dut,5, "after hold")
    for _ in range(10):
        await tick(dut,1)
        check (dut,5, "still hold during loop")


# TODO(viet): test_wrap - reach the maximum value, check the next count is 0.
#             Use len(dut.count) for the width instead of hardcoding 255.
@cocotb.test()
async def test_wrap(dut):
    await start(dut)
    dut.en.value = 1 # enable counting

    width = len(dut.count) # expecting 8
    max_count = (1 << width) - 1
    for i in range(max_count):
        check(dut,i,"compare counter and cycle")
        await tick(dut,1)
        

    check(dut,max_count,"equals to 255/max_count?")
    await tick(dut,1)
    check(dut,0,"next count now 0")
    

@cocotb.test()
async def test_random_vs_model(dut):
    """Random stimulus checked against a reference model on every cycle."""
    await start(dut)
    mask = (1 << len(dut.count)) - 1
    model = 0
    for cycle in range(500):
        rst = int(random.random() < 0.05)
        en = int(random.random() < 0.5)
        dut.rst.value = rst
        dut.en.value = en
        await tick(dut)
        if rst:
            model = 0
        elif en:
            model = (model + 1) & mask
        check(dut, model, f"cycle {cycle} (rst={rst} en={en})")
