"""The registries (framework/stats): every metric and mean has what the scoring and the report need, and is tested by name."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from stats import means, metrics, presets

TESTS = Path(__file__).parent


def is_tested(name: str, *files: str) -> bool:
    text = "\n".join((TESTS / f).read_text(encoding="utf-8") for f in files)
    return bool(re.search(rf"[\"\'\.]{re.escape(name)}[\"\'\(\s,\)\[]", text))


@pytest.mark.parametrize("name", sorted(metrics.REGISTRY))
def test_every_metric_has_a_purpose_a_polarity_a_scale_a_note_and_a_test(name):
    m = metrics.REGISTRY[name]
    assert m.name == name
    assert m.category in metrics.CATEGORIES
    assert m.polarity in ("lower", "higher", "one", "zero", "descriptor")
    assert m.scale in ("linear", "log")
    assert m.note.strip(), "say what it measures and what it is blind to"
    assert is_tested(name, "test_stats_metrics.py"), f"no test names {name}"


@pytest.mark.parametrize("name", sorted(metrics.REGISTRY))
def test_a_scored_metric_has_ordered_thresholds_and_the_reason_for_them(name):
    m = metrics.REGISTRY[name]
    if m.polarity == "descriptor":
        assert m.thresholds is None                                       # a descriptor: it has no better or worse
        return
    if m.gate is not None and m.thresholds is None:                       # a gate only: its level is its test
        assert m.gate > 0 and m.note.strip()
        return
    assert m.thresholds is not None and m.why.strip(), f"{name}: thresholds and why"
    good, bad = m.thresholds
    assert (good > bad) if m.polarity == "higher" else (good < bad)


def test_the_defaults_are_the_nine_and_the_two_integrity_metrics_which_gate_only_when_asked_and_n_eff_is_shown():
    used = {m.category for m in metrics.REGISTRY.values()}
    assert used == set(metrics.CATEGORIES)
    assert set(presets.ranking_metrics()) == {
        "chi2_sigma", "poisson_dev", "log_yield_ratio", "log_dev_shrunk", "log_dev_l4", "tilt", "pull_autocorr", "peak_pull2",
        "log_ratio_roughness", "peak_bin_ratio", "yield_sign"}
    assert {n for n, m in metrics.REGISTRY.items() if m.gate is not None} == {"peak_bin_ratio", "yield_sign"}
    assert {n for n, m in metrics.REGISTRY.items() if m.shown} == {"n_eff"} and metrics.REGISTRY["n_eff"].thresholds == (1000.0, 100.0)
    on = {metrics.REGISTRY[n].category for n in presets.ranking_metrics()}
    assert set(metrics.CATEGORIES) - on == {"similarity", "quality"}
    assert list(metrics.CATEGORIES) == ["compatibility", "normalisation", "accuracy", "similarity", "trend", "defects",
                                        "integrity", "quality"]


def test_a_default_table_holds_nine_scored_two_gates_and_one_shown_beside_the_fixed_columns():
    from stats import table
    extra = [c for c in table.columns_for(table.default_metrics()) if c not in table.STATISTIC_COLUMNS]
    assert len(extra) == 9 + 2 + 1 and "chi2_ndf" in table.STATISTIC_COLUMNS and "chi2_ndf" not in presets.ranking_metrics()


def test_the_default_preset_holds_the_defaults_in_registry_order_and_the_registry_no_flag():
    """framework/presets/default.toml owns the defaults: [stats] metrics the scored, the shown and the gates, [ranking]
    metrics the scored, each a registry metric, in the registry's order."""
    assert presets.stats_metrics() == ("chi2_sigma", "poisson_dev", "log_yield_ratio", "log_dev_shrunk", "log_dev_l4", "tilt",
                                       "pull_autocorr", "peak_pull2", "log_ratio_roughness", "n_eff", "peak_bin_ratio", "yield_sign")
    assert presets.ranking_metrics() == tuple(n for n in presets.stats_metrics() if n != "n_eff")
    order = list(metrics.REGISTRY)
    for names in (presets.stats_metrics(), presets.ranking_metrics()):
        assert all(n in metrics.REGISTRY for n in names) and sorted(names, key=order.index) == list(names)
    assert set(presets.stats_metrics()) == {n for n, m in metrics.REGISTRY.items()
                                            if n in presets.ranking_metrics() or m.shown or m.gate is not None}
    assert not hasattr(metrics.REGISTRY["chi2_sigma"], "default")


def test_a_metric_that_needs_no_reference_says_so_and_a_pooled_one_is_flagged():
    for m in metrics.REGISTRY.values():
        if m.category == "quality":
            assert not m.needs_reference, m.name
        if m.pool:
            assert "pool-dependent" in m.note, m.name


@pytest.mark.parametrize("name", sorted(means.REGISTRY))
def test_every_mean_has_a_guard_a_note_an_error_rule_and_a_test(name):
    m = means.REGISTRY[name]
    assert m.name == name and m.guard.strip() and m.note.strip() and callable(m.error)
    assert is_tested(name, "test_stats_means.py"), f"no test names {name}"


def test_every_purpose_says_what_it_asks_and_every_metric_has_a_title():
    assert set(metrics.QUESTIONS) == set(metrics.CATEGORIES)
    assert all(text.strip().endswith((".", "?")) for text in metrics.QUESTIONS.values())
    assert set(metrics.TITLES) == set(metrics.REGISTRY)
    assert set(metrics.FORMULAS) <= set(metrics.REGISTRY)


@pytest.mark.parametrize("name", sorted(metrics.REGISTRY))
def test_a_metric_describes_itself_with_its_thresholds_and_a_setting_overrides_them(name):
    m = metrics.REGISTRY[name]
    text = metrics.describe(name)
    assert text.startswith(f"{metrics.title_of(name)}: {m.note}")
    assert (" Costs 0 " in text) == (m.thresholds is not None) and "Scored from" not in text
    assert ("Why these: " in text) == bool(m.thresholds and m.why)
    if m.thresholds:
        said = metrics.describe(name, (0.5, 2.0))
        assert said.endswith(", 1 at 2, and grows more slowly " + ("below" if m.polarity == "higher" else "beyond")
                             + " (see Cost of a metric).") and "0.5" in said and "Why these" not in said


def test_every_polarity_has_a_glyph_an_ascii_form_a_name_and_a_phrase():
    assert {p for p, _ in metrics.FORMS} == set(metrics.POLARITIES) and len(metrics.FORMS) == 6
    said = {(metrics.glyph(m), metrics.glyph(m, ascii=True), metrics.shown_name(m)) for m in metrics.REGISTRY.values()}
    assert ("↓0", "[v0]", "Lower the Better · floor 0") in said and ("↓", "[v]", "Lower the Better · no floor") in said
    assert metrics.glyph(metrics.REGISTRY["chi2_sigma"]) == "↓" and metrics.glyph(metrics.REGISTRY["tilt"]) == "↓0"
    assert metrics.glyph(metrics.REGISTRY["pull_autocorr"], ascii=True) == "[=0]"
    assert metrics.shown_name(metrics.REGISTRY["pull_autocorr"]) == "Target Zero"
    assert all(metrics.phrase(m) for m in metrics.REGISTRY.values())
    assert metrics.REGISTRY["n_eff"].scale == "log"
    assert {n for n, m in metrics.REGISTRY.items() if m.scale == "log"} == {"n_eff"}


def test_an_old_id_is_an_alias_of_one_metric_and_never_a_metric_itself():
    assert len(metrics.ALIASES) == 24
    for old, new in metrics.ALIASES.items():
        assert old not in metrics.REGISTRY, old
        assert new in metrics.REGISTRY, (old, new)
        assert metrics.resolve(old) == new
    assert metrics.resolve("tilt") == "tilt"
    assert metrics.ALIASES["wmape_yield"] == "yield_weighted_abs_dev" and metrics.ALIASES["wmape_axis"] == "mean_abs_ratio_dev"


def test_no_two_metrics_share_a_function():
    fns = [m.fn for m in metrics.REGISTRY.values()]
    assert len(fns) == len(set(fns))


def test_an_old_id_evaluates_and_describes_as_its_new_one():
    import numpy as np
    from stats import bins
    lo = np.arange(10, dtype=float)
    ref = np.full(10, 10.0)
    curve = bins.Curve(lo, lo + 1, ref * np.linspace(0.9, 1.2, 10), ref * 0.05, ref, ref * 0.05)
    assert metrics.evaluate("shape", curve) == metrics.evaluate("log_dev_shrunk", curve)
    assert metrics.describe("worst") == metrics.describe("peak_pull2")


def test_target_zero_and_the_floor():
    """`zero` is scored on |value|, its thresholds on |value| as given; a lower metric with a floor of 0 is never below
    it on any curve; `chi2_sigma` (a z) has no floor; one orientation serves the summary's per-metric order."""
    import math
    from plot.figures import bars
    from test_stats_metrics import spectrum, true_curves
    autocorr = metrics.REGISTRY["pull_autocorr"]
    assert autocorr.polarity == "zero" and autocorr.thresholds == (0.35, 0.8)
    assert autocorr.excess(-0.9) == autocorr.excess(0.9) == pytest.approx(0.55 / 0.45) and autocorr.cost(-0.2) == 0.0
    assert bars._distance("pull_autocorr", -0.6) == bars._distance("pull_autocorr", 0.6) == 0.6
    assert bars._distance("yield_ratio", 0.0) is None and bars._distance("tail_slope", -2.0) == -2.0
    assert metrics.REGISTRY["chi2_sigma"].floor is None
    assert metrics.REGISTRY["chi2_sigma"].cost(-3.0) == 0.0
    curves = [spectrum(), spectrum(scale=1.2), spectrum(tilt=0.6), spectrum(bump=(10, 20.0)), spectrum(hole=12),
              spectrum(logx=True), *true_curves(n=10)]
    floored = [m for m in metrics.REGISTRY.values() if m.polarity == "lower" and m.floor == 0.0 and not m.pool]
    assert floored
    for m in floored:
        values = [m(c) for c in curves]
        assert all(v >= 0 for v in values if not math.isnan(v)), (m.name, values)
    assert all(m.floor in (0.0, None) for m in metrics.REGISTRY.values())
