# P6 · Old forms refused; the rewrite script

Design: [R42](../../design_plans/20_stats/R42_stats.md) A15, Q6, S-26; Z1. Rules: [work.md](../../../docs/rules/work.md) § Rewriting a work dir; [code.md](../../../docs/rules/code.md) (an old form is an unknown key, refused, with no rename table).

## The old forms

Today three are read through a bridge, each saying "(round 44 refuses it; its script rewrites it)". Three more come from this round.

| Old form | Read today by | New form |
|---|---|---|
| `[stats] sets = ["<plot set>"]` (or `compute`, read at pickup) | `stats/spec.py:165` (`like = "plot:<name>"`, bridged) | `[stats.sets.<name>] like = "plot:<name>"` |
| `over_pages` in `[ranking]` or a plot set's | `runner/measures.py:250`, `stats/method.py:197` | `over_objects` |
| a `weights` glob keyed by a page (`<cell>/d01*`) | `runner/measures.py:255`, `stats.chain.bridged` | keyed by the observable (its last part) |
| `[stats] bars` | P2.1 | removed (the `strata` view) |
| `[plot.figures.<f>] class = "metric"` | P1.3 | `[stats.sets.<s>] views = ["+metric:<name>:<quantity>"]` |
| a `cell` key (`[[report.section]] cells`, …) | P5.1 | `batches` |

## Steps

**P6.1 The bridges go** (S; Z1).
- Each of the first three is refused naming its new form and the script: `[stats] sets names the plot set both: write [stats.sets.both] like = "plot:both" (forge/rewrites/stats_forms.py rewrites it)`.
- `X6`'s code (`ranking_bridges`, `StatSet.bridged`, `read_as`, the method record's bridge line) goes. `stats.chain.bridged` stays only if the script imports it (it does not: the script is outside the package, so it carries its own).
- Acceptance: a fixture config of each old form is refused naming the new one; the fixture written in the new form plans.
- Check: `python -m pytest -q tests/runner/test_stats_stage.py tests/runner/test_chain_scopes.py tests/runner/test_key_spelling.py tests/runner/test_rankstats.py`.
- Files: `framework/stats/spec.py`, `framework/runner/measures.py`, `framework/stats/method.py`, `framework/stats/chain.py`, `framework/schema/run.toml` (`[ranking.over_pages]` removed) + generated, tests.
- Blocked by: P2.1, P5.1.

**P6.2 The script** (M).
- `forge/rewrites/stats_forms.py`, gitignored, in `mpl_only.py`'s shape: `--dry-run`, `--record <time>`, `--verify`, `--out`, `--files`, `--work DIR`.
- **What it rewrites,** each of the table's six:
  - `configs/**/*.toml`;
  - each Run's snapshot config, its digest in `snapshot.toml` recomputed;
  - each Run's `plot.toml`, where a form is in it.
- **Work.md's rules, each a test:**
  - it reads `heimdall runs` first and refuses a work dir with a live run;
  - it refuses a file no TOML parser reads (listed by hand);
  - it rewrites keys, never prose (a comment naming `over_pages` stays);
  - it backs up exactly what it writes, under `forge/backups/stats_forms/`;
  - it names each dry run's record by its time;
  - a test seam's `--out` is never a real backup's path;
  - it calls no command whose `--plan` writes.
- **Each change made twice:** on the parsed TOML and on the text, the text parsed again and equal, else by hand (as `mpl_only.py`).
- **`--verify`:** today's code loads each rewritten errand and each Run's plot document, and each snapshot's digest is its file's.
- **Tests:** `forge/rewrites/stats_forms/tests/` (beside the script, gitignored with it), on fixture work dirs under `forge/scratch/` with every old form, one live run, one unparsable file and one comment naming a form.
- Acceptance: the tests pass; a fixture work dir rewritten then verified plans clean; a second run finds nothing.
- Check: `python -m pytest -q forge/rewrites/stats_forms/tests/`.
- Files: `forge/rewrites/stats_forms.py`, `forge/rewrites/stats_forms/tests/` (new, never committed).
- Blocked by: P6.1.

**P6.3 The dry run over every work dir** (S; ⏸ Z1).
- `stats_forms.py --dry-run --work <dir>` for each work dir in `~/Himinbjorg/workdirs.toml`, read only. The records go under `forge/rewrites/stats_forms/records/<time>/`, one report per work dir.
- **Shown to the developer at the round's end:** each work dir's count by form, each file listed by hand, each refused (a live run).
- **The real run is asked then,** and only run on the developer's order, one work dir at a time, each verified.
- Until it runs, an old-form work dir is refused naming its new form and the script (P6.1), which is the round's intent.
- Acceptance: a record for each registered work dir; nothing under any work dir changed (each dir's `find -newer` the run's start finds nothing).
- Check: the records; `git -C <dir> status --short` unchanged for each work dir that is a repository.
- Blocked by: P6.2.
