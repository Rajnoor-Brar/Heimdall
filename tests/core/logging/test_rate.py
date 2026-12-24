"""Rate and ETA (round 62 P8b; design 31 · 04): the time-aware BEMA equals the plain bias-corrected EMA at regular
beats; ten beats crowded into one `beat_max` weigh as one; a fleet with a straggler gives an ETA locked to it
(`basis = "tail"`); no total, or too few samples, is `unknown`."""

from __future__ import annotations

import pytest

from core.logging.rate import Bema, Eta, Rate, duration, run_eta, summed, task_eta
from core.execution.settings import defaults as runs_defaults

ALPHA, BEAT = 0.1, 2.0


def test_the_keys_defaults_are_04s():
    defaults = runs_defaults()
    assert (defaults["rate_alpha"], defaults["rate_min_samples"]) == (0.1, 3)


def test_at_regular_beats_it_is_the_plain_bias_corrected_ema():
    rates = [100, 120, 80, 95, 130, 110, 105, 90, 140, 100, 99, 101]
    bema, x, m = Bema(ALPHA, BEAT, min_samples=1), 0.0, 0.0
    bema.add(0.0, 0.0)
    for n, r in enumerate(rates, start=1):
        x += r * BEAT
        bema.add(n * BEAT, x)
        m = ALPHA * r + (1 - ALPHA) * m
        assert bema.value == pytest.approx(m / (1 - (1 - ALPHA) ** n), rel=1e-12, abs=1e-12)
    assert bema.rate().method == f"BEMA α=0.10 over 2.0 s beats, {len(rates)} samples"


def test_ten_beats_in_one_beat_max_weigh_as_one():
    steady, burst = Bema(ALPHA, BEAT), Bema(ALPHA, BEAT)
    for est in (steady, burst):
        est.add(0.0, 0.0)
        for n in range(1, 21):
            est.add(n * BEAT, 100.0 * n * BEAT)
    t, x = 20 * BEAT, 100.0 * 20 * BEAT
    steady.add(t + BEAT, x + 1000.0 * BEAT)                       # one beat at 1,000/s
    for k in range(1, 11):                                        # the same, as ten beats inside it
        burst.add(t + k * BEAT / 10, x + 1000.0 * k * BEAT / 10)
    assert burst.value == pytest.approx(steady.value, rel=1e-9)
    m = 100 * (1 - (1 - ALPHA) ** 20) * (1 - ALPHA) + ALPHA * 1000      # one beat's weight on the new rate
    assert steady.value == pytest.approx(m / (1 - (1 - ALPHA) ** 21), rel=1e-12)
    ten = Bema(ALPHA, BEAT)                                       # ten whole beats at 1,000/s would weigh far more
    ten.add(0.0, 0.0)
    for n in range(1, 31):
        ten.add(n * BEAT, 100.0 * min(n, 20) * BEAT + 1000.0 * max(n - 20, 0) * BEAT)
    assert ten.value > 2 * burst.value


def test_too_few_samples_is_no_rate():
    bema = Bema(ALPHA, BEAT, min_samples=3)
    for n in range(3):
        bema.add(n * BEAT, n * 50.0)
    assert bema.value is None and "no rate below 3" in bema.rate().method
    bema.add(3 * BEAT, 150.0)
    assert bema.value == pytest.approx(25.0)
    assert task_eta(10, 100, Bema(ALPHA, BEAT).rate()).seconds is None


def test_a_tasks_eta():
    eta = task_eta(400, 1000, Rate(value=20.0), now_ms=1000)
    assert (eta.seconds, eta.finish_ms) == (30.0, 31_000)
    assert task_eta(400, None, Rate(value=20.0)) == Eta(seconds=None, method="no total")


def test_a_straggler_locks_the_eta_to_the_tail():
    fleet = summed([Rate(value=4000.0), Rate(value=5000.0), Rate(value=5400.0)], what="foremen")
    assert fleet.value == 14400.0 and fleet.method == "sum of 3 of 3 foremen"
    running = {"pth02": Eta(seconds=60.0), "pth13": Eta(seconds=11820.0), "pth07": Eta(seconds=None)}
    eta = run_eta(1_440_000, fleet, running, foremen=3, pending=1, later=("post", "stats", "plot"))
    assert (eta.seconds, eta.basis) == (11820.0, "tail")
    assert eta.method == ("points ETA 3h17m (tail: slowest running pth13); fleet 14.4k ev/s from 3 foremen, "
                          "1 pending; post, stats, plot after")
    drained = run_eta(1_440_000, fleet, {"pth02": Eta(seconds=60.0)}, foremen=3)
    assert (drained.seconds, drained.basis) == (100.0, "fleet")


def test_no_point_left_has_no_eta():
    """What follows the points is not estimated: 0 s would be read as the Run's end."""
    fleet = summed([Rate(value=100.0)], what="foremen")
    eta = run_eta(0, fleet, {}, foremen=1, later=("stats", "plot"))
    assert eta.seconds is None and eta.method == "no point left to run; stats, plot after"
    assert run_eta(0, fleet, {"p/merge": Eta(seconds=9.0)}, foremen=1).seconds == 9.0


def test_no_fleet_rate_is_unknown():
    eta = run_eta(1000, summed([Rate(value=None)], what="foremen"), {"p": Eta(seconds=5.0)}, foremen=1)
    assert (eta.seconds, eta.basis) == (None, "unknown")


def test_an_eta_that_waits_for_prepares_says_how_many():
    none = summed([Rate(value=None)], what="foremen")
    assert run_eta(1000, none, {}, foremen=1, prepares=3).method == "points ETA unknown: waits for 3 prepares; no fleet rate yet from 1 foremen"
    assert "1 prepare;" in run_eta(1000, none, {}, foremen=1, prepares=1).method


@pytest.mark.parametrize("seconds, text", [(41, "41s"), (125, "2m05s"), (11820, "3h17m")])
def test_durations(seconds, text):
    assert duration(seconds) == text
