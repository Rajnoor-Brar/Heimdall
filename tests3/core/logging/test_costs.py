"""What logging costs (round 61 P4c; design 31 03 § Cost): a fresh measure within a factor of two of `costs.COSTS`, as
tests/runner/test_record_volume.py holds today's volumes; measured as `COSTS` was, on the same sizes."""

from __future__ import annotations

import pytest

from core.logging import costs

FACTOR = 2.0


@pytest.fixture(scope="module")
def measured():
    return costs.measure()


@pytest.mark.parametrize("level", list(costs.COSTS))
def test_each_level_within_a_factor_of_two(measured, level):
    for what, kept in costs.COSTS[level].items():
        got = measured[level][what]
        for unit, value in kept.items():
            assert value / FACTOR <= got[unit] <= value * FACTOR, (level, what, unit, got[unit], value)


def test_the_levels_order():
    c = costs.COSTS
    assert c["normal"]["traces"]["bytes"] < c["throughput"]["traces"]["bytes"]
    assert c["normal"]["stream"]["bytes"] < c["throughput"]["stream"]["bytes"]
    assert c["archive"]["packed"]["bytes"] < c["archive"]["traces"]["bytes"]
