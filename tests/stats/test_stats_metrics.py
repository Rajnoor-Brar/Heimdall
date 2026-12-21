"""The metrics (framework/stats/metrics.py) on built spectra: each defect raises its own metric most, and a true curve
with Poisson noise stays under every `good` threshold. The old table's columns equal statstable's on a hand-made page."""

from __future__ import annotations

import math

import numpy as np
import pytest

from plots import statstable
from core.primitives.errors import HeimdallError
from stats import bins, metrics, metrics_shape, presets

N = 40
RNG = np.random.default_rng(20261107)


def spectrum(*, scale=1.0, tilt=0.0, bump=None, hole=None, noise=False, logx=False) -> bins.Curve:
    """A falling exponential reference, 40 bins over [0, 8] (log x: [1, 1000]), and a curve made from it."""
    edges = np.geomspace(1.0, 1000.0, N + 1) if logx else np.linspace(0.0, 8.0, N + 1)
    lo, hi = edges[:-1], edges[1:]
    x = (lo + hi) / 2
    u = (x - x.min()) / (x.max() - x.min())
    ref = 1000.0 * np.exp(-3.0 * u) * (hi - lo)
    ref = ref / (hi - lo)                                               # a density, as the curves are
    ref_err = 0.02 * ref
    y = ref * scale * np.exp(tilt * (u - 0.5))
    if bump is not None:
        y[bump[0]] *= bump[1]
    if hole is not None:
        y[hole] = 0.0
    err = 0.02 * np.maximum(y, 0.01 * ref)
    if noise:                                                           # two independent samples of one truth
        sample = lambda: RNG.poisson(ref * (hi - lo) * 100)
        raw_r, raw = sample(), sample()
        ref, ref_err = raw_r / 100 / (hi - lo), np.sqrt(np.maximum(raw_r, 1)) / 100 / (hi - lo)
        y, err = raw / 100 / (hi - lo), np.sqrt(np.maximum(raw, 1)) / 100 / (hi - lo)
    return bins.Curve(lo, hi, y, err, ref, ref_err, logx=logx)


def all_metrics(curve: bins.Curve) -> dict[str, float]:
    return {name: metrics.REGISTRY[name](curve) for name in presets.ranking_metrics()}


def good(name: str) -> float:
    return metrics.REGISTRY[name].thresholds[0]


def test_the_curve_is_its_own_reference_costs_nothing():
    c = spectrum()
    c = bins.Curve(c.lo, c.hi, c.ref_y, c.ref_err, c.ref_y, c.ref_err)
    for name, value in all_metrics(c).items():
        cost = metrics.REGISTRY[name].cost(value)                  # chi2_sigma reads below 0: within good
        assert cost != cost or cost == pytest.approx(0, abs=1e-9), name   # pull_autocorr of no pull at all: NaN, skipped


def test_twenty_percent_high_is_a_normalisation_defect():
    got = all_metrics(spectrum(scale=1.2))
    assert got["log_yield_ratio"] == pytest.approx(math.log(1.2), rel=0.05)
    assert got["log_yield_ratio"] > metrics.REGISTRY["log_yield_ratio"].thresholds[1]            # worse than `bad`
    assert got["tilt"] < good("tilt")                                       # not a tilt: the ratio is flat
    # and it is exactly as bad the other way round
    assert all_metrics(spectrum(scale=1 / 1.2))["log_yield_ratio"] == pytest.approx(got["log_yield_ratio"], rel=0.05)


def test_a_tilt_is_found_by_tilt_and_not_by_log_yield_ratio():
    got = all_metrics(spectrum(tilt=0.6))
    assert got["tilt"] == pytest.approx(0.6, rel=0.05)                      # the ratio changes by e^0.6 across the page
    assert got["tilt"] > metrics.REGISTRY["tilt"].thresholds[1]
    assert got["log_yield_ratio"] < metrics.REGISTRY["log_yield_ratio"].thresholds[1]             # the yield is nearly right


def test_one_bin_times_twenty_is_a_defect_for_peak_pull2():
    got = all_metrics(spectrum(bump=(N // 3, 20.0)))
    assert got["peak_pull2"] > metrics.REGISTRY["peak_pull2"].thresholds[1]
    assert got["peak_pull2"] > 20 * all_metrics(spectrum(scale=1.01))["peak_pull2"]
    assert got["tilt"] < metrics.REGISTRY["tilt"].thresholds[1]             # one bin does not make a trend


def test_one_bin_zero_is_finite_and_found():
    got = all_metrics(spectrum(hole=N // 2))
    assert all(math.isfinite(v) for v in got.values())
    assert got["peak_pull2"] > good("peak_pull2")
    assert got["log_dev_shrunk"] > good("log_dev_shrunk") or got["peak_pull2"] > metrics.REGISTRY["peak_pull2"].thresholds[1]


def true_curves(n=60, seed=1000):
    global RNG
    out = []
    for i in range(n):
        RNG = np.random.default_rng(seed + i)
        out.append(spectrum(noise=True))
    return out


QUALITY = ("n_eff", "hole_fraction", "log_roughness", "smoothness_chi2", "tail_nonlinearity")          # no reference needed


def scored(m):
    return m.thresholds is not None and not m.pool and (m.needs_reference or m.name in QUALITY)


def test_a_true_curve_with_noise_costs_almost_nothing_under_every_metric():
    """A candidate that is the reference's truth, as noisy as the reference (60 draws of 40 bins): the median cost is
    under 5 % of the way from good to bad and the 90th percentile under half. The thresholds were set on this."""
    curves = true_curves()
    for m in metrics.REGISTRY.values():
        if not scored(m):
            continue
        losses = np.array([m.cost(m(c)) for c in curves])
        assert np.nanmedian(losses) <= 0.05, (m.name, np.nanmedian(losses))
        assert np.nanpercentile(losses, 90) <= 0.5, (m.name, np.nanpercentile(losses, 90))


def test_log_x_changes_the_drawn_width_not_the_yield():
    lin, log = spectrum(scale=1.2), spectrum(scale=1.2, logx=True)
    assert log.drawn.sum() == pytest.approx(3.0)                            # log10(1000) decades
    assert lin.drawn.sum() == pytest.approx(8.0)
    assert metrics.log_yield_ratio(lin) == pytest.approx(metrics.log_yield_ratio(log), rel=0.05)


def test_a_curve_with_no_reference_bins_has_nothing_to_say():
    c = spectrum()
    empty = bins.Curve(c.lo, c.hi, c.y, c.err, np.zeros(N), np.zeros(N))
    assert math.isnan(metrics.log_dev_shrunk(empty)) and math.isnan(metrics.tilt(empty)) and math.isnan(metrics.log_yield_ratio(empty))


def test_tilt_needs_three_usable_bins():
    c = spectrum(tilt=0.5)
    two = bins.Curve(c.lo[:2], c.hi[:2], c.y[:2], c.err[:2], c.ref_y[:2], c.ref_err[:2])
    assert math.isnan(metrics.tilt(two))


def test_the_barycentre_of_a_steep_wide_bin_sits_left_of_its_middle():
    edges = np.array([0.0, 1.0, 4.0])
    ref = np.array([100.0, 100.0 * math.exp(-4.0)])                         # λ = ln(ref0/ref1)/Δx per the next bin
    c = bins.Curve(edges[:-1], edges[1:], ref, 0.1 * ref, ref, 0.1 * ref)
    assert metrics.centres(c, "barycentre")[0] < metrics.centres(c, "mid")[0]
    with pytest.raises(ValueError):
        metrics.centres(c, "median")


def test_an_unknown_metric_lists_the_known():
    with pytest.raises(HeimdallError) as caught:
        metrics.evaluate("nope", spectrum())
    assert "chi2_ndf" in str(caught.value)


def test_the_old_columns_are_statstables_on_the_same_bins(tmp_path):
    """yield_weighted_abs_dev, yield_ratio, mean_bin_ratio, mean_abs_ratio_dev and chi2_ndf, from the bins, are what Paint's totals make."""
    for logx in (False, True):
        c = spectrum(scale=1.1, tilt=0.3, bump=(7, 2.0), logx=logx)
        rows = list(zip(c.lo, c.hi, c.y, c.err, c.ref_y, c.ref_err))
        w = c.width
        totals = dict(ref_area=float(np.sum(c.ref_y * w)), cmp_area=float(np.sum(c.y * w)),
                      abs_area=float(np.sum(np.abs(c.y - c.ref_y) * w)))
        ratio = c.y / c.ref_y
        totals.update(ratio_area=float(np.sum(np.abs(ratio - 1) * c.drawn)), ratio_sum=float(np.sum(ratio * c.drawn)),
                      ratio_width=float(np.sum(c.drawn)))
        s2 = c.err**2 + c.ref_err**2
        want = {
            "yield_weighted_abs_dev": totals["abs_area"] / totals["ref_area"],
            "yield_ratio": totals["cmp_area"] / totals["ref_area"],
            "mean_bin_ratio": totals["ratio_sum"] / totals["ratio_width"],
            "mean_abs_ratio_dev": totals["ratio_area"] / totals["ratio_width"],
            "chi2_ndf": float(np.sum((c.y - c.ref_y) ** 2 / s2) / len(rows)),
        }
        for name, value in want.items():
            assert metrics.REGISTRY[name](c) == pytest.approx(value, rel=1e-12), (name, logx)


# ── the opt-in catalogue ──────────────────────────────────────────────────────────────────────

def loss(name: str, curve: bins.Curve, **settings) -> float:
    m = metrics.REGISTRY[name]
    return m.cost(m(curve, **settings))


def flat(n=N, ref=10.0, ref_err=1.0, y=None, err=None, width=1.0, logx=False) -> bins.Curve:
    """n equal bins with the same reference value, the curve y (default: the reference)."""
    lo = np.arange(n, dtype=float) * width + (1.0 if logx else 0.0)
    ref_a = np.full(n, ref)
    y_a = ref_a.copy() if y is None else np.asarray(y, dtype=float)
    return bins.Curve(lo, lo + width, y_a, np.full(n, ref_err) if err is None else np.asarray(err, dtype=float),
                      ref_a, np.full(n, ref_err), logx=logx)


def test_the_poisson_deviance_of_one_bin_by_hand():
    """n_c = 12 against n_r = 10, one count per unit (σ_ref = √(ref/Δx), so s = 1): 2 [2 + 10 ln(10/12)]."""
    c = flat(n=1, ref=10.0, ref_err=math.sqrt(10.0), y=[12.0], err=[1.0])
    d2, use = metrics.deviance(c)
    assert use[0] and d2[0] == pytest.approx(2 * (2 + 10 * math.log(10 / 12)))
    assert metrics.poisson_dev(c) == pytest.approx(d2[0])


def test_the_deviance_floor_is_half_an_unweighted_count():
    """A hole in a reference bin worth s = 100 counts per unit of content: n_c is floored at 0.5/s, so the bin costs
    2 s [0.005 − 10 + 10 ln(10/0.005)], a number and not infinity."""
    c = flat(n=1, ref=10.0, ref_err=1.0, y=[0.0], err=[0.0])          # (ref/σ)² / (ref·Δx) = 100/10 = 10
    s = (10.0 / 1.0) ** 2 / 10.0
    n_c = 0.5 / s
    want = 2 * s * (n_c - 10 + 10 * math.log(10 / n_c))
    assert metrics.deviance(c)[0][0] == pytest.approx(want)
    assert math.isfinite(want)


def test_a_reference_bin_with_no_content_costs_twice_the_curve_floor():
    c = flat(n=1, ref=0.0, ref_err=0.0, y=[3.0], err=[0.1])
    assert metrics.deviance(c)[0][0] == pytest.approx(2 * 3.0)       # s = 1, n_r = 0: 2 n_c


def test_chi2_sigma_is_wilson_hilferty():
    """40 bins each with a squared pull of 2: χ²/ndf = 2 and Z = (2^⅓ − (1 − 2/360)) / √(2/360)."""
    sigma = math.sqrt(1.0 + 1.0)                                     # σ² + σ_ref² with both errors 1
    c = flat(n=40, ref=10.0, ref_err=1.0, y=np.full(40, 10.0 + math.sqrt(2) * sigma), err=np.full(40, 1.0))
    assert metrics.chi2_ndf(c) == pytest.approx(2.0)
    a = 2 / 360
    assert metrics.chi2_sigma(c) == pytest.approx((2 ** (1 / 3) - (1 - a)) / math.sqrt(a))
    assert metrics.chi2_sigma(c) == pytest.approx(3.57, abs=0.01)


def test_chi2_sigma_is_one_sided():
    c = spectrum()                                                    # the curve a few percent off, errors 2 %: χ² under 1
    c = bins.Curve(c.lo, c.hi, c.ref_y * 1.001, c.err, c.ref_y, c.ref_err)
    assert metrics.chi2_sigma(c) < 0 and metrics.REGISTRY["chi2_sigma"].cost(metrics.chi2_sigma(c)) == 0


def test_a_yield_off_by_twenty_percent_costs_the_yield_and_ratio_metrics_and_not_the_shape_ones():
    c = spectrum(scale=1.2)
    for name in ("yield_weighted_abs_dev", "yield_ratio", "mean_bin_ratio", "mean_abs_ratio_dev", "poisson_dev", "chi2_sigma"):
        assert loss(name, c) > 0.7, name
    for name in ("js_divergence", "ad_distance", "log_ratio_roughness", "pull_autocorr", "log_roughness"):
        assert loss(name, c) == pytest.approx(0, abs=1e-6), name        # a shift is invisible to them by design
    assert metrics.js_divergence(c) == pytest.approx(0, abs=1e-12) and metrics.ad_distance(c) == pytest.approx(0, abs=1e-12)


def test_a_tilt_costs_the_trend_and_the_shape_distances_and_not_roughness():
    c = spectrum(tilt=0.6)
    assert loss("pull_autocorr", c) > 1.0                                      # one sign, then the other, across the page
    assert loss("js_divergence", c) > 0.1 and loss("ad_distance", c) > 0.4
    assert loss("log_ratio_roughness", c) == pytest.approx(0, abs=1e-6)         # a straight tilt has no second difference
    assert metrics.pull_autocorr(spectrum(scale=1.2)) < 0.35                   # a uniform shift has no trend once its mean is gone


def test_one_bin_times_twenty_costs_the_defect_metrics_and_the_intrinsic_ones():
    c = spectrum(bump=(N // 3, 20.0))
    for name in ("peak_deviance", "log_ratio_roughness", "log_roughness", "smoothness_chi2", "js_divergence", "ad_distance", "log_dev_l4", "poisson_dev"):
        assert loss(name, c) >= 1.0, name
    assert loss("pull_autocorr", c) < 0.1                                      # an isolated spike has no neighbour like it
    assert loss("tail_excess_sigma", c) == pytest.approx(0, abs=1e-6)              # and it is not in the tail


def test_one_bin_zero_costs_the_hole_metrics():
    c = spectrum(hole=N // 2)
    assert metrics.hole_fraction(c) == pytest.approx(1 / N)
    for name in ("peak_deviance", "log_ratio_roughness", "log_roughness", "smoothness_chi2", "log_dev_l4"):
        assert loss(name, c) >= 1.0, name
    assert loss("hole_fraction", c) == pytest.approx(math.log2(1 + (1 / N) / 0.10))      # z = (1/N) / 0.10, compressed


def test_a_tail_excess_is_found_by_tail_excess_sigma_and_pooled():
    c = spectrum()
    y = c.y.copy()
    y[-8:] *= 1.15
    c = bins.Curve(c.lo, c.hi, y, c.err, c.ref_y, c.ref_err)
    assert metrics.tail_excess_sigma(c) > metrics.REGISTRY["tail_excess_sigma"].thresholds[1]
    clean = spectrum()
    one = clean.y.copy()
    one[-1] *= 1.04                                                    # one bin 4 % high is within its errors
    assert metrics.tail_excess_sigma(bins.Curve(c.lo, c.hi, one, c.err, c.ref_y, c.ref_err)) < metrics.REGISTRY["tail_excess_sigma"].thresholds[0]


def test_the_tail_is_the_last_bins_when_the_reference_has_too_few_past_ninety_percent():
    c = flat(n=12, y=[10.0] * 6 + [12.0] * 6)                          # a flat reference: 90 % is bin 11, one bin
    # the last max(2, 12 // 4) = 3 bins are the tail, so only they count: 3 bins of +2 with σ² = 2
    assert metrics.tail_excess_sigma(c) == pytest.approx(3 * 2.0 / math.sqrt(3 * 2.0))


def test_log_dev_l4_counts_an_outlier_far_more_than_a_fluctuation():
    quiet = flat(n=20, y=[10.0 * 1.05] * 20)
    spike = flat(n=20, y=[10.0] * 19 + [100.0])
    assert metrics.log_dev_l4(quiet) == pytest.approx(math.log(1.05))
    assert metrics.log_dev_l4(spike) > 10 * metrics.log_dev_l4(quiet)


def test_mean_abs_ratio_dev_counts_every_unit_of_the_axis_alike():
    narrow = np.array([1.0] * 30 + [10.0] * 3)                        # 30 narrow bins, then 3 wide
    lo = np.concatenate(([0.0], np.cumsum(narrow)[:-1]))
    ref = np.full(33, 10.0)
    y = ref.copy()
    y[-3:] *= 1.25
    c = bins.Curve(lo, lo + narrow, y, np.full(33, 0.1), ref, np.full(33, 0.1))
    assert metrics.mean_abs_ratio_dev(c) == pytest.approx(0.25 * 30 / 60)       # 30 of 60 units are 25 % off


def test_pull_autocorr_separates_scatter_from_a_systematic_with_the_same_chi2():
    sign = np.tile([1.0, -1.0], 20)
    scatter = flat(n=40, y=10 + sign * 1.0)
    block = flat(n=40, y=10 + np.repeat([1.0, -1.0], 20) * 1.0)
    assert metrics.chi2_ndf(scatter) == pytest.approx(metrics.chi2_ndf(block))
    assert metrics.pull_autocorr(scatter) < -0.9 and metrics.pull_autocorr(block) > 0.9
    assert math.isnan(metrics.pull_autocorr(flat(n=7, y=[11.0] * 7)))


def test_peak_deviance_k_is_settable_and_a_spike_counts_in_full_whatever_its_own_error():
    c = flat(n=40, y=[10.0] * 39 + [200.0], err=[1.0] * 39 + [200.0])  # an MC spike whose error is as large as itself
    assert metrics.peak_pull2(c) < 1.0                                       # excused by its own error bar
    assert metrics.peak_deviance(c, k=1) > 1000
    assert metrics.peak_deviance(c, k=1) > metrics.peak_deviance(c, k=3) > metrics.peak_deviance(c)


def test_log_ratio_roughness_ignores_a_shift_and_a_line_and_not_a_kink():
    x = np.arange(20, dtype=float)
    ref = np.full(20, 10.0)
    lin = bins.Curve(x, x + 1, ref * np.exp(0.5 + 0.1 * (x + 0.5)), ref * 0.01, ref, ref * 0.01)
    assert metrics.log_ratio_roughness(lin) == pytest.approx(0, abs=1e-12)
    kink = bins.Curve(x, x + 1, ref * np.exp(0.2 * np.abs(x - 9.5)), ref * 0.01, ref, ref * 0.01)
    assert metrics.log_ratio_roughness(kink) > 0.0


def test_the_barycentre_of_a_wide_bin_moves_the_trend_the_right_way():
    """An exact exponential tilt, y/ref = e^(βx) per unit x on coarse bins: with the bin contents integrated, the
    ratio of contents is e^(β·barycentre-ish) and the barycentre reading is closer to β than the middle's."""
    lam, beta, edges = 1.0, 0.1, np.array([0.0, 1.0, 2.0, 4.0, 8.0, 14.0])
    lo, hi = edges[:-1], edges[1:]
    integral = lambda k: (np.exp(-k * lo) - np.exp(-k * hi)) / k            # ∫ e^(−k x) dx over each bin
    ref = integral(lam) / (hi - lo)
    y = integral(lam - beta) / (hi - lo)                                    # density e^(−(λ−β) x): ratio e^(βx)
    c = bins.Curve(lo, hi, y, y * 0.001, ref, ref * 0.001)
    want = beta * (hi[-1] - lo[0])
    mid, bary = metrics.tilt(c, centres_mode="mid"), metrics.tilt(c, centres_mode="barycentre")
    assert abs(bary - want) < abs(mid - want)
    assert bary == pytest.approx(want, rel=0.05)


def test_n_eff_flags_one_huge_weight():
    c = spectrum()
    assert metrics.n_eff(c) > metrics.REGISTRY["n_eff"].thresholds[0]
    y, err = c.y.copy(), c.err.copy()
    y[10] *= 1000
    err[10] = y[10]
    spiky = bins.Curve(c.lo, c.hi, y, err, c.ref_y, c.ref_err)
    assert metrics.n_eff(spiky) < 3 and loss("n_eff", spiky) >= 1.0
    assert metrics.REGISTRY["n_eff"].cost(1e6) == 0


def test_the_hole_fraction_leaves_a_tail_of_zeros_alone():
    c = spectrum()
    y = c.y.copy()
    y[-5:] = 0.0
    assert metrics.hole_fraction(bins.Curve(c.lo, c.hi, y, c.err, c.ref_y, c.ref_err)) == 0.0


def test_the_tail_fit_finds_the_rate_and_how_straight_it_is():
    c = spectrum()
    assert metrics.tail_slope(c) == pytest.approx(3.0 / 7.8, rel=1e-9)    # ref = 1000 e^(−3u), u over the middles 0.1 to 7.9
    assert metrics.tail_nonlinearity(c) == pytest.approx(0, abs=1e-9)
    y = c.y.copy()
    y[-10:] *= np.exp(-0.8 * np.arange(10) ** 2 / 20)                    # a tail that bends
    bent = bins.Curve(c.lo, c.hi, y, c.err, c.ref_y, c.ref_err)
    assert metrics.tail_nonlinearity(bent) > metrics.tail_nonlinearity(c) + 0.01
    assert metrics.REGISTRY["tail_slope"].polarity == "descriptor" and metrics.REGISTRY["tail_slope"].thresholds is None


def test_js_divergence_and_ad_distance_are_blind_to_normalisation_and_js_is_bounded():
    a, b = spectrum(scale=1.0), spectrum(scale=7.0)
    assert metrics.js_divergence(b) == pytest.approx(0, abs=1e-12) and metrics.ad_distance(b) == pytest.approx(0, abs=1e-12)
    far = flat(n=10, y=[10.0] * 5 + [0.0] * 5, err=[0.1] * 10)
    far = bins.Curve(far.lo, far.hi, np.array([10.0] * 5 + [0.0] * 5), far.err, np.array([0.0] * 5 + [10.0] * 5), far.ref_err)
    assert metrics.js_divergence(far) == pytest.approx(1.0)                         # disjoint shapes: the bound, in bits


def test_ad_distance_counts_a_gap_in_the_tail_more_than_cramer_von_mises_does():
    """AD is the Cramér–von Mises sum with the weight 1/(F(1−F)): the same cumulative gap, made deep in the tail,
    counts several times more relative to the plain sum than one made in the bulk. JS, by mass, finds the bulk's."""
    ref = np.exp(-0.5 * np.arange(30))
    lo = np.arange(30, dtype=float)

    def cvm(c):
        p, q = c.y * c.width, c.ref_y * c.width
        fc, fr = np.cumsum(p / p.sum())[:-1], np.cumsum(q / q.sum())[:-1]
        return float(np.sum((fc - fr) ** 2 * (q / q.sum())[:-1]))

    def with_error(at):
        y = ref.copy()
        y[at] *= 2.0
        return bins.Curve(lo, lo + 1, y, y * 0.01, ref, ref * 0.01)

    bulk, deep = with_error(0), with_error(20)
    assert metrics.ad_distance(deep) / cvm(deep) > 5 * metrics.ad_distance(bulk) / cvm(bulk)
    assert metrics.js_divergence(bulk) > metrics.js_divergence(deep)


def test_consensus_dev_is_the_shape_against_the_pool_s_median():
    base = spectrum()
    pool = [bins.Curve(base.lo, base.hi, base.ref_y * f, base.err, base.ref_y, base.ref_err) for f in (1.0, 1.0, 1.0, 1.0, 1.3)]
    odd = metrics.REGISTRY["consensus_dev"](pool[-1], pool=pool)
    fine = metrics.REGISTRY["consensus_dev"](pool[0], pool=pool)
    assert fine == pytest.approx(0, abs=1e-12) and odd == pytest.approx(math.log(1.3), rel=0.1)
    assert math.isnan(metrics.REGISTRY["consensus_dev"](pool[0], pool=pool[:2])) and math.isnan(metrics.REGISTRY["consensus_dev"](pool[0]))
    assert metrics.REGISTRY["consensus_dev"].pool and not metrics.REGISTRY["consensus_dev"].needs_reference


def test_the_cost_is_the_hinged_excess_compressed_and_works_for_every_direction():
    m = metrics.REGISTRY
    ly = m["log_yield_ratio"]                                                       # lower, thresholds (0.02, 0.15)
    assert ly.excess(0.02) == 0 and ly.excess(0.085) == pytest.approx(0.5) and ly.excess(0.15) == pytest.approx(1)
    assert ly.cost(0.01) == 0 and ly.cost(0.15) == pytest.approx(1)                 # the fixed points: 0 within good, 1 at bad
    assert ly.cost(0.085) == pytest.approx(math.log2(1.5))                          # z = 0.5
    assert ly.cost(0.02 + 3 * 0.13) == pytest.approx(2.0)                           # z = 3: c = log2(4)
    zs = [1.5, 2.0, 4.0, 9.0, 170.0]
    cs = [ly.cost(0.02 + z * 0.13) for z in zs]
    assert all(c2 - c1 < z2 - z1 for (z1, c1), (z2, c2) in zip(zip(zs, cs), zip(zs[1:], cs[1:])))   # slower than z beyond bad
    ne = m["n_eff"]                                                                 # higher, log scale, (1000, 100): q(g) = −3, q(b) = −2
    assert ne.excess(1000) == 0 and ne.excess(10 ** 2.5) == pytest.approx(0.5) and ne.excess(100) == pytest.approx(1)
    assert ne.excess(316.2) == pytest.approx(0.5, abs=1e-4) and ne.excess(1e6) == 0 and math.isnan(ne.excess(0.0))
    assert m["yield_ratio"].cost(1.0) == 0 and m["yield_ratio"].cost(1.2) == pytest.approx(m["yield_ratio"].cost(1 / 1.2))
    assert math.isnan(ly.cost(math.nan)) and ly.cost(math.inf) == math.inf
    assert ly.excess(0.1, thresholds=(0.0, 0.2)) == pytest.approx(0.5)              # a setting overrides the registry's
    with pytest.raises(HeimdallError, match="descriptor"):
        m["tail_slope"].cost(1.0)


# ── the gate metrics ──────────────────────────────────────────────────────────────────────────

def test_a_clean_curve_passes_every_gate_and_has_no_negative_share():
    c = spectrum(noise=True)
    assert metrics.evaluate("peak_bin_ratio", c) < 1
    assert metrics.evaluate("yield_sign", c) == 0.0 and metrics.evaluate("negative_share", c) == 0.0


def test_a_bin_ten_thousand_times_its_reference_is_four_decades():
    c = spectrum(bump=(5, 1e4))
    assert metrics.evaluate("peak_bin_ratio", c) == pytest.approx(4.0, abs=1e-12)


def test_a_negative_yield_fails_on_a_cross_section_page_and_is_not_asked_on_a_normalised_one():
    from dataclasses import replace
    c = spectrum()
    negative = replace(c, y=-c.y)
    assert metrics.evaluate("yield_sign", negative) == 1.0
    assert math.isnan(metrics.evaluate("yield_sign", replace(negative, normalised=True)))
    assert metrics.evaluate("yield_sign", c) == 0.0


def test_half_the_yield_in_negative_bins_is_a_negative_share_of_a_half():
    from dataclasses import replace
    c = spectrum()
    y = np.full(c.n, 1.0) / c.width
    y[: c.n // 2] *= -1                                                 # equal widths: half the |yield| below zero
    assert metrics.evaluate("negative_share", replace(c, y=y)) == pytest.approx(0.5, abs=1e-12)


def test_peak_bin_ratio_is_nan_with_no_positive_reference():
    from dataclasses import replace
    c = spectrum()
    assert math.isnan(metrics.evaluate("peak_bin_ratio", replace(c, ref_y=np.zeros(c.n))))


def test_a_gate_is_a_level_and_a_gate_metric_is_scored_by_default_and_in_every_table():
    from stats import table
    assert metrics.REGISTRY["peak_bin_ratio"].gate == 3.0 and metrics.REGISTRY["peak_bin_ratio"].thresholds == (1.0, 3.0)
    assert metrics.REGISTRY["yield_sign"].gate == 1.0 and metrics.REGISTRY["yield_sign"].thresholds == (0.0, 1.0)
    assert metrics.REGISTRY["negative_share"].gate is None and metrics.REGISTRY["negative_share"].category == "quality"
    assert {"peak_bin_ratio", "yield_sign"} <= set(table.default_metrics())
    assert {"peak_bin_ratio", "yield_sign"} <= set(presets.ranking_metrics())


# ── round 50 P4: the opt-in metrics of R42 § Phase 7 ─────────────────────────────────────────────────────────

def opt_in(name, curve, **settings):
    return metrics.REGISTRY[name](curve, **settings)


def test_the_new_metrics_are_opt_in_and_each_says_what_it_is_blind_to():
    """P4: none is in the default preset, so no set's numbers move; each has thresholds, their why and a blind spot."""
    for name in ("w1_shift", "runs_z", "bump_z", "band_depth"):
        m = metrics.REGISTRY[name]
        assert name not in presets.ranking_metrics() and name not in presets.stats_metrics()
        assert m.thresholds and "10⁴" in m.why or name == "band_depth"
        assert "lind" in m.note, name
    assert metrics.REGISTRY["band_depth"].pool and metrics.REGISTRY["band_depth"].polarity == "higher"


def test_w1_shift_of_a_copy_moved_by_d_is_d_over_the_span():
    """P4.1: a shape moved by whole bins, its CDF linear in each bin, reads its shift over the axis to 1e-9."""
    edges = np.linspace(0.0, 8.0, N + 1)
    shape = np.zeros(N)
    shape[10:20] = np.exp(-np.arange(10) / 3)
    for k in (1, 3, 7):
        moved = bins.Curve(edges[:-1], edges[1:], np.roll(shape, k), shape * 0.01, shape, shape * 0.01)
        assert opt_in("w1_shift", moved) == pytest.approx(k * 0.2 / 8.0, abs=1e-9)
    assert opt_in("w1_shift", spectrum(scale=1.3)) == pytest.approx(0, abs=1e-12)          # blind to normalisation


def test_runs_z_is_at_its_bound_for_alternating_signs_and_within_good_for_random_ones():
    """P4.1: 40 alternating residuals reach R = N, z = (N − μ)/σ; 10⁴ draws of random signs are within good at p97."""
    c = spectrum()
    alternating = bins.Curve(c.lo, c.hi, c.ref_y * (1 + 0.01 * (-1.0) ** np.arange(N)), c.err, c.ref_y, c.ref_err)
    mu, var = 2 * 20 * 20 / 40 + 1, (21 - 1) * (21 - 2) / 39
    assert opt_in("runs_z", alternating) == pytest.approx((40 - mu) / math.sqrt(var), abs=1e-12)
    rng = np.random.default_rng(20261208)
    signs = rng.choice([-1.0, 1.0], size=(10_000, N))
    z = np.array([opt_in("runs_z", bins.Curve(c.lo, c.hi, c.ref_y * (1 + 0.01 * s), c.err, c.ref_y, c.ref_err)) for s in signs])
    good, bad = metrics.REGISTRY["runs_z"].thresholds
    assert np.nanpercentile(np.abs(z), 97) <= good and np.nanmax(np.abs(z)) < bad
    assert opt_in("runs_z", spectrum(tilt=0.6)) < -bad                                  # a tilt: two long runs
    assert math.isnan(opt_in("runs_z", spectrum(scale=1.2)))                            # wholly above: a normalisation's


def test_bump_z_puts_one_planted_bump_past_bad_and_the_same_curve_without_it_within_good():
    """P4.1: a 10 % excess over three bins of a curve as noisy as its reference is past bad; without it, within good."""
    global RNG
    good, bad = metrics.REGISTRY["bump_z"].thresholds
    for seed in range(5):
        RNG = np.random.default_rng(seed)
        c = spectrum(noise=True)
        bumped = c.y.copy()
        bumped[15:18] *= 1.10
        assert opt_in("bump_z", c) <= good
        assert opt_in("bump_z", bins.Curve(c.lo, c.hi, bumped, c.err, c.ref_y, c.ref_err)) > bad
    assert opt_in("bump_z", spectrum(scale=0.8)) == -metrics_shape.Z_MOST           # no run above its expectation


def test_band_depth_puts_a_planted_outlier_lowest_and_a_pool_too_small_is_left_empty_and_said():
    """P4.2: among 20 true curves of one truth, one 30 % high in every bin reads 2/20, the least; under three curves NaN,
    and the stage says why."""
    from plots import measure
    global RNG
    RNG = np.random.default_rng(20261208)
    pool = [spectrum(noise=True) for _ in range(19)]
    c = pool[0]
    pool.append(bins.Curve(c.lo, c.hi, c.ref_y * 1.3, c.err, c.ref_y, c.ref_err))
    depth = [opt_in("band_depth", p, pool=pool) for p in pool]
    assert int(np.argmin(depth)) == 19 and depth[19] == pytest.approx(2 / 20)
    assert min(depth[:19]) > metrics.REGISTRY["band_depth"].thresholds[0]
    assert math.isnan(opt_in("band_depth", c, pool=pool[:2]))
    assert measure.pooled_short("best", ["chi2_ndf", "band_depth"], 1) == (
        "stats: best: band_depth rank(s) a point among the set's others, which needs 3 points; it has 1: left empty")
    assert measure.pooled_short("best", ["chi2_ndf"], 1) == "" and measure.pooled_short("best", ["band_depth"], 3) == ""
