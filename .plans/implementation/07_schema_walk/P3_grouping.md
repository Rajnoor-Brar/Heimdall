# P3: one grouping, one cache

Verified when a drawing parses its figures once and groups them by class once, and the five stamp-and-rebuild sites use one helper.

## P3.1 Figures parsed once a drawing · S
- **Acceptance:**
  - `plot.by_class(errand) -> dict[str, list[Figure]]` parses `figures(errand)` once and groups the figures by class, in the declared order within a class. It is cached on the errand for the drawing: a field `Errand.figures_cache` (declared, because the dataclass has slots since round 06), reset by any function that changes `errand.plot`;
  - each `f.kind == "<c>"` and `f.kind in (…)` filter in `plot.py` (16 at `fc70439`; `grep -nE '\.kind (==|in) ' framework/runner/plot.py`) reads `by_class(errand)["<c>"]`;
  - `derived_figures`, which rewrites derived figures as defined ones, works on the grouping's `derived` list.
- **Files:** `framework/runner/plot.py`, `framework/runner/config.py` (the field), `tests/runner/test_plot.py`.
- **Check:** `grep -cE '\.kind (==|in|!=) "' framework/runner/plot.py` prints `0`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_across.py`, then the slow `tests/integration/test_plot_stage.py` and `tests/integration/test_heimdall_plot.py` alone.
- **Seam:** a test patches `plot.figures` to count its calls. One drawing of a scratch Run calls it once.
- **Blocked by:** P2.3.
- **Log:** done (5a897af). Deviation: no `Errand.figures_cache` field. `plot.figures` keeps the last 16 parses keyed by the [plot] table's identity and file, each with a deep copy it is compared with, so a table changed in place (a test pops a key) or anew (`doc.plot = {...}`) parses again; a field would need every writer of `.plot` (Errand and plotdoc.Doc) to reset it. `by_class(errand)` and `group(figures)` (for the lists a drawing makes, `derived_figures`' among them) replace the 16 filters, and measure.py's metric one. A defined figure's `claimed` test lost its redundant `kind` check. The check's grep: 1 hit left, `interface.kind == "product"` (a tool interface, not a figure). Seam: a scan and an overlay figure parsed once through validate, --plan, by_class and figures; a new table and an in-place change each parse again.

## P3.2 One `_cached` · XS
- **Acceptance:**
  - `plot._cached(target: Path, stamp: Path, digest: str, build: Callable[[], None]) -> bool` returns `False` without building when `target` and `stamp` exist and the stamp holds `digest`. Otherwise it runs `build()`, writes the stamp, and returns `True`;
  - the five sites use it: the `App_yd2rt --keep-raw` conversion, `merge`, and the three figure builders (the merged, the per-set and the derived figures' YODA files). Each one's digest is computed as today, so no file is rebuilt that was not.
- **Files:** `framework/runner/plot.py`, `tests/runner/test_plot.py`, `tests/runner/test_merge_yoda.py`.
- **Check:** `grep -c "stamp.write_text\|\.sha256\"" framework/runner/plot.py` prints at most `2` (the helper and the stamp's name); `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_merge_yoda.py tests/runner/test_set_merge.py`.
- **Seam:**
  - `_cached` called twice with one digest builds once, and with a new digest builds again;
  - a drawing run twice over unchanged points rebuilds nothing (the build functions are patched to count).
- **Blocked by:** P3.1.
- **Log:** done (5a897af). `plot._cached(target, stamp, digest, build)`; six sites, not five: convert, merge, and the scan, set-merge, derived and merged-figure YODA builders. Each digest as before; a stamp compares with surrounding whitespace trimmed (convert wrote its digest with a newline, the others without). One `stamp.write_text` left (the helper's). Seam: test_cached_builds_once_a_digest_and_again_for_a_new_one. The "drawing twice rebuilds nothing" seam is left to the integration tests (test_plot_stage's), green.
