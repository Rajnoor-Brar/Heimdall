# 02 · Implementation method

One concern a commit, the test failing on the old code first, the live doc in the same commit. The live doc is `docs/live/grand-ranking-choices.md` (it owns the ranking's choices until I-152 crystallises them); add to it, rather than writing a new page.

## P1 · Target Zero and the floor

### Step 1.1 · `zero` polarity, scored on |value| (S)
- **Acceptance:** `REGISTRY["pull_autocorr"].excess(-0.9) == excess(0.9)`. `chi2_sigma` is unchanged in score. The registry test of [Design](Design.md) passes.
- **Files:** `framework/stats/metrics.py`.
- **Test seam:** `tests/runner/test_stats_registry.py`, `test_stats_metrics.py`.
- **Check:** `pytest tests/runner/test_stats_registry.py tests/runner/test_stats_metrics.py -q`
- **Blocked by:** none.

### Step 1.2 · The names and glyphs from the metric (S)
- **Acceptance:** no `GLYPH[`, `ASCII[` or `PHRASE[` indexed by a bare polarity remains. The headers show ↓0 or ↓ by floor. The reading key lists the five names.
- **Files:** `stats/metrics.py`, `plot/figures/bars.py`, `runner/rankcmd.py`, `runner/report.py`, `plot/figures/typeset.py`, `plot/figures/webpage.py`, `stats/ranking.py` (the record's polarity line).
- **Test seam:** `tests/runner/test_rank_cli.py` (terminal headers), `test_summary_layout.py`, `test_report.py`. A golden text changes: the step names it.
- **Check:** `pytest tests/runner/test_rank_cli.py tests/runner/test_summary_layout.py tests/runner/test_report.py tests/runner/test_stats_ranking.py -q`
- **Blocked by:** 1.1.

## P2 · `trim_min`

### Step 2.1 · The floor, the schema key, the record's sentence (XS)
- **Acceptance:** three peer groups give `g = 0` and the sentence in the record. `trim_min = 0` gives today's numbers exactly.
- **Files:** `stats/means.py`, `stats/ranking.py`, `framework/schema/run.toml`; regenerated `docs/reference/`.
- **Test seam:** `tests/runner/test_stats_means.py` (the count), `test_ranking_settings.py` (the key reaches the marginal).
- **Check:** `pytest tests/runner/test_stats_means.py tests/runner/test_ranking_settings.py tests/runner/test_docs.py -q`
- **Blocked by:** none.

## P3 · The key-metrics table

### Step 3.1 · The table as a summary item (S)
- **Acceptance:** the fixture Run's summary holds a key-metrics table after each marginal, in PDF, HTML and the report. Its "Made by" is present. `heimdall rank --detail` prints it.
- **Files:** `plot/figures/bars.py` (`summary_model`), `runner/rankcmd.py`; the renderers only if a field is missing.
- **Test seam:** `tests/runner/test_statstable.py` (the model holds the item, with values computed from three fake rows by hand); `test_rank_cli.py` for `--detail`.
- **Check:** `pytest tests/runner/test_statstable.py tests/runner/test_rank_cli.py tests/runner/test_report_build.py -q`
- **Blocked by:** 1.2 (its headers use the new glyphs).

## Probe after the round (reported, not a gate)

On a copy in `forge/scratch/` of a real study's Run, re-rank with and without 1.1. Report how many points move, and by how much, in the round's report. Nothing is written into the work dir.

## The full suite, at the round's end

Fast suite, then the slow suite, each alone.
