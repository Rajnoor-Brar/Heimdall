# P3 · `heimdall u-res rank`

Design: [R42](../../design_plans/20_stats/R42_stats.md) S-24. Live doc: `docs/live/rank.md` (read at pickup; the command's live page).

Today `rank` (`cli_parse.py:228-246`) has `--sets`, `--by`, `--baseline`, `--by-value`, `--by-page` and `--json`. R42 named `--set`; round 05's `--sets` is kept (code and an earlier decision win; the plan's decision log, D2).

## Steps

**P3.1 `--within` and `--analysis`** (S).
- `--within Q=V [Q=V …]`: the leaderboard of the points with those values (round 44's `strata` rows), read from the set's tables, never ranked again. A value the set never held is refused naming the set's values.
- `--analysis ID`: that analysis' table printed (`marginals`, `head_to_head`, `ensemble`, …), as `--json` with `--json`. An id the set lacks is refused naming its analyses.
- Both work over Runs together, each Run's block in turn, as `--sets` does.
- Acceptance: on the copy's Run, `--within` prints the stratum's board equal to its `strata.csv` rows; `--analysis marginals` prints its table; an unknown value or id is refused naming the known ones.
- Check: `python -m pytest -q tests/runner/test_rank_cli.py tests/runner/test_one_cli.py`.
- Files: `framework/runner/cli_parse.py`, `framework/runner/rankcmd.py`, `framework/runner/complete.py`, `tests/runner/test_rank_cli.py`.
- Blocked by: P1.4.

**P3.2 `--by-page` → `--by-observable`** (XS).
- `--by-observable OBS` replaces `--by-page`: each matching observable's board, then its marginals' headlines (`rankcmd.by_page_of` `:410`, `_by_page` `:423`, renamed with it).
- `--by-page` is refused naming `--by-observable` (code.md: an old form is refused, never mapped).
- Acceptance: `--by-observable` prints what `--by-page` printed; `--by-page` is refused naming it; `complete.py` offers the new one.
- Check: `python -m pytest -q tests/runner/test_rank_cli.py tests/runner/test_complete.py`.
- Files: `framework/runner/cli_parse.py`, `framework/runner/rankcmd.py`, `framework/runner/complete.py`, tests.
- Blocked by: P3.1.

**P3.3 Live doc and reference** (XS). The command's live doc; `docs/reference/` regenerated (`heimdall docs --regenerate`, read at pickup).
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P3.2.
