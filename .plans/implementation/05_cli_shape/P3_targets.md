# P3: the words of a target

Verified when every positional and option that names a thing uses G3's metavars, and `--points` filters, with one help sentence, on every command that has it.

## P3.1 `JOB`, `AER`, `AE` · M
- **The rule (G3):**
  - **`JOB`:** the registry's `N`, `pid:N` or `id:<tail>` (round 01 made it);
  - **`AER`:** `<A>/<E>/<R>`, one Run, with `<R>` = `NN_<label>`;
  - **`AE`:** `<A>/<E>`, an errand's Runs;
  - **`AE|AER`:** either, an AE meaning each of its Runs. It is used by `plot`, `stats` and `report` (round 04 made theirs) and by `status`. `<A>/<E>/across` is a form of AE's, named in the AE sentence;
  - **`CONFIG`:** the errand file, for `run`, `check`, `cluster`, `clean` and `status`'s other form.
  - "Run" stays the noun in prose, and no metavar is `RUN`.
- **Acceptance:**
  - `rank`, `diff` and `tag` take an `AER` only (G3). `diff`'s two positionals are at `fc70439:354-355`, and `rank`'s is at `:160`;
  - `show` and `log` take `AER [POINT [TOOL]]` (`record_options`' positionals);
  - `rank`'s `--across` (`:163`) becomes the target `<A>/<E>/across`, through round 04's resolver `plot_documents`, extended to the statistics folder of `<A>/<E>/across`;
  - `status` takes `AE|AER` or `CONFIG` (today `config` and `configuration`, `:226-228`);
  - each metavar's sentence is one module constant (`AER_HELP`, `AE_HELP`, `TARGETS_HELP`), used by every help that names it;
  - the glossary gains rows for **AE** and **AER**, through the live doc.
- **Files:** `framework/runner/cli.py` (every `metavar=`, positional and `record_options`), `framework/runner/rankcmd.py`, `framework/runner/diffcmd.py`, `framework/runner/status.py`, `framework/runner/complete.py` (it completes by metavar: `grep -n "metavar\|RUN" framework/runner/complete.py`), `docs/reference/commands.md` (regenerated), `tests/runner/test_rank_cli.py`, `tests/runner/test_diff.py`, `tests/runner/test_status.py`, `tests/runner/test_complete.py`.
- **Check:**
  - a script at `$HEIMDALL/forge/scratch/metavars.py` builds `cli.parser()` and walks every action of every subparser. It prints each metavar that names a target and is not in `{"JOB", "AER", "AE", "AE|AER", "CONFIG"}`. An allowlist of value metavars sits in the script: `KEY=VALUE`, `NAMES`, `N`, `M`, `SEL`, `FILE`, `DIR`, `TIME`, `WHAT`, `TAG`, `ID` and any other the walk shows, each written to the log. The script prints nothing;
  - `grep -c 'metavar="RUN"' framework/runner/cli.py` prints `0`;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_rank_cli.py tests/runner/test_diff.py tests/runner/test_status.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:** `rank <A>/<E>/across` on a scratch errand-level statistics folder gives what `rank <A>/<E> --across` gave. `--across` is refused on `rank`.
- **Blocked by:** P2.2.
- **Log:** c1d00f5. Deviations: `rank` takes AE|AER and `<A>/<E>/across` (not AER only); `log`/`show` keep `AER[/POINT[/TOOL]]`; `status` is `CONFIG|AER`; `diff --points` keeps its own help (names and globs).

## P3.2 `--points` filters · S
- **Acceptance:**
  - `run --points`, `plot --points` and `diff --points` each keep only the points SEL names, with one help sentence (a constant): `"only these points: tags, indices, names, globs or quantity=tag, comma-separated"`;
  - `plot`'s ad hoc page set (today `--points SEL`, `dest="page_points"`: a set of those points, in the order given, in `points/`) becomes `--sets points=SEL`. That is a set named `points`, built as `page_points` builds it today, whose order is SEL's;
  - `plot --points SEL` filters the members every set draws.
  - `narrowed_by` (`cli.py`) names `--sets`, `--points` and nothing else (its `--page-points` entry goes with `page_points`).
- **Files:** `framework/runner/cli.py`, `framework/runner/plot.py` and `framework/runner/plotdoc.py` (where `page_points` is read: `grep -rn "page_points" framework/runner/`), `tests/runner/test_plot.py`, `tests/runner/test_selectors.py`, `tests/runner/test_diff.py`.
- **Check:** `grep -rn "page_points" framework/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_selectors.py tests/runner/test_diff.py tests/runner/test_docs.py`.
- **Seam:** on a scratch Run of four points:
  - `plot --sets points=3,1 --plan` gives one set with points 3 then 1;
  - `plot --points 1,2 --plan` gives every set with points 1 and 2 only.
- **Blocked by:** P3.1.
- **Log:** d976ee4. `cli.picked_members` through `sweep.chosen_points`; `--sets points=SEL` must be last.
