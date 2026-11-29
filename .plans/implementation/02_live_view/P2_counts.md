# P2: the counts

Verified when the statistics count moves through the bar graphs, the summary is a phase of its own, and the long steps the audit's 4.3 names emit a total.

## P2.1 The statistics count through the bar graphs · S
- **Acceptance:**
  - `bars.draw` takes `counted=None` and calls it after each page's image; `write_set` passes its `counted` there and no longer calls it in the reading loop;
  - before the summary, `bars.draw` emits the phase `"summary"` (the shape the report's passes use, `report.py:2454`), through a `phase=None` callback that `write_set` passes;
  - the total is the number of pages with rows.
- **Files:** `framework/plot/figures/bars.py` (`draw`, `:1016-1030`), `framework/runner/statstable.py` (`write_set`, `:152-183`), the caller that builds `counted` (find it with `grep -n "counted=" framework/runner/*.py`), `tests/runner/test_statstable.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_statstable.py -k count`.
- **Seam:** `write_set` with `module=` a fake that has `bars.draw`'s real signature and records the order of its own calls and the counter's. The test asserts that the counter's last call follows the last page drawn and precedes the summary's phase.
- **Blocked by:** none.
- **Log:**
  - 2026-11-25: `bars.draw(counted=None, phase=None)`: `counted(n)` after the n-th page with rows, `phase("summary")` before the summary; `write_set` passes both (and `phase=`, new), its reading loop counts nothing; `plot.py`'s caller passes `phasing`, at the latest count, and a set with no rows counts its pages at its end. Seam: the real `bars` with `page` and `summary_of` replaced by recorders (stronger than a fake module: the order is the real `draw`'s): page, counted 1, page, counted 2, phase summary, summary. Check: test_statstable 28 passed; test_plot, test_report_build, test_snapshot, test_rank_cli, test_status 328 passed. Deviations in Implementation_Notes.md.

## P2.2 The other long steps count · S
- **Acceptance:** each of these emits `step … started` with a total and counts by its unit:
  - `library adopt` (by point);
  - `library verify` (by point);
  - `clean`'s scan (by Run folder);
  - the pre and post stages (by tool, so that their row shows `done/total`).
- **Files:** `framework/runner/library.py` (`verify`, `:280`; `adopt`, `:390`), `framework/runner/cli.py` (`clean`; the pre/post stage in `run_one`), `framework/runner/progress.py` if a helper is needed, `tests/runner/` beside each (find each command's test with `grep -ln "library\|clean" tests/runner/`).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -k "adopt or verify or clean or pre_tools"`.
- **Seam:** a recording `progress.Reporter` (the real class with its sink replaced) per command, asserting the `started` event's total and the last count equal to it.
- **Blocked by:** P2.1.
- **Log:**
  - 2026-11-25: `library.verify(scope, report=None)` (`verify`, by entry; total from the entry folders listed first), `library.adopt(…, report=None)` (`adopt`, by point of points.json, a skipped point counted too), `house.clean_targets(…, report=None)` (`scan`, by planned Run folder); `post._run_stage` under a bus: a section of stage `pre`/`post`, step `tools`, counted on each tool's exit by `post._Counting`, a bus wrapper (a subscriber cannot emit: `Bus.emit` holds its lock while subscribers hear). The CLI hands these commands no reporter: no bus there, so nothing would be shown (Implementation_Notes). Seam: a real `progress.Reporter` on a real `Bus` whose step events are kept: adopt (4, 4), verify (4, 4), scan (1, 1), post's `tools` (1, [1]) and its stage ended `ok`. Check: `-k "adopt or verify or clean or pre_tools"` 28 passed; tests/integration/test_post.py 11 passed. Phase suite: 2811 passed, 35 failed: 34 in test_plot_stage, whose fake `bars.draw` (`_unreported`) lacked P2.1's `counted` and `phase` (fixed in its own commit, P2.1's miss), and test_docs (MAP.md, regenerated). test_plot_stage and test_docs then 655 passed.
