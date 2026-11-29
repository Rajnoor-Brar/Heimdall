# P5: the grids

Verified when points that ended before the view started are printed as grids, five names to a row by default, one grid per verdict with its count and hint, and points ending while the view is on keep today's blocks.

The developer's addition of 2026-11-23 (D3, D4). The developer's sample, for the shape:

```
── 12 points complete (--rerun to run them again)
 <point name> | <point name> | <point name> | <point name> | <point name>
 <point name> | <point name> | <point name> | <point name> | <point name>
 <point name> | <point name>
```

## P5.1 The grid · XS
- **Acceptance:** a pure function `watch.grid(names: list[str], columns: int, width: int | None) -> list[str]`:
  - it gives rows of `columns` names, in the order given, joined by ` | `, each row starting with one space. The last row holds what is left;
  - each cell is padded to the longest name given;
  - with `width` (the console's columns), a cell that would make a row longer than `width` is cut to fit, its last character `…`. A cell is never under 8 characters: below that, `columns` is lowered until it fits;
  - `width=None` (the plain view, a worker's log) cuts nothing.
- **Files:** `framework/runner/watch.py`, `tests/runner/test_live.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py -k grid`.
- **Seam:** a table test of `grid`: 12 names in 5 columns give 3 rows of 5, 5 and 2; at `width=40`, 5 columns of 20-character names are cut with `…`, and no row is over 40; at `width=20`, the columns are lowered; with `width=None`, nothing is cut.
- **Blocked by:** P4.2.
- **Log:**
  - 2026-11-25: `watch.grid(names, columns, width)`; a row's trailing padding is stripped. Seam (a table): 12 names in 5 give 5, 5, 2 uncut; 20-character names at width 40 are cut to 11 with `…` in 3 columns (5 columns of 8 would need 53), at width 20 in 2; with no width nothing is cut. Check: `-k grid` 4 passed.

## P5.2 The groups, from the snapshot and a run's start · S
- **Acceptance:**
  - **The groups,** in this order, each printed only when it has a point:

    | Group | Its points | The header's hint |
    |---|---|---|
    | complete | `skipped` because complete (the message `watch.py:177` gives today, `complete, skipped (--rerun to run it again)`) | `--rerun to run them again` |
    | held | `skipped` because another session runs it (`execute.py:155-160`) | today's skip message's who, once per holder |
    | done | `done` | none |
    | failed | `failed` | `heimdall log <A>/<E>/<R>/<point> says why` |
    | stopped | `stopped` | the hint today's block gives a stopped point |

    Each group is a header, `── <n> point(s) <group> (<hint>)`, then `watch.grid` of its names by index, with `columns` from P5.3 and `width` the console's (the live view) or `None` (the plain view).
  - **From the snapshot:** P4.2's `("ended", groups)` is printed this way, above the live frame (the live view prints it as it prints a block today, through `say`).
  - **From a run's start:** `State` holds the `skipped` point events that come before the run's first `point started`, or before its `run finished`, whichever comes first. Then it gives them as one `("ended", groups)`. After that, a `skipped` event is printed as today's one line.
  - **Points that end while the view is on** keep today's blocks (`PlainView._block`, `LiveView._block`).
- **Files:** `framework/runner/watch.py`, `tests/runner/test_live.py`, `docs/live/live-view.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py`.
- **Seam:**
  - a `PlainView` writing into an `io.StringIO`, fed a `run started`, 7 `skipped` (complete), then a `point started` and a `done`: the output holds `── 7 points complete (--rerun to run them again)` with rows of 5 and 2, then that point's block;
  - a `LiveView` into the 100×24 console, fed P4.2's snapshot: a `done` grid and a `failed` grid with its hint, above the frame.
- **Blocked by:** P5.1.
- **Log:**
  - 2026-11-25: `_show` prints ("ended", groups) as header, grid, blank, each line through `_text` (the live view escapes markup); `PlainView._grid_width()` None, `LiveView._grid_width()` the console's (LiveView's `_width(cell)` was taken); `PlainView.columns = 5` until P5.3. `State.gathered[run]` from `run started`, until the run's first `point started` (whose items follow the grid) or another run event. Seam: a PlainView's 7 skips give `── 7 points complete (--rerun to run them again)`, rows of 5 and 2, then point 8/8's block; a LiveView's snapshot gives the done grid and `── 3 points failed (heimdall log Demo/jets/01_pdf/<point> says why)`. test_status's block test now reads the grid first (the change P5.2 makes). Check: test_live, test_status, test_detach, test_runs 258 passed.

## P5.3 The grid's width, in `machine.toml` · XS
- **Acceptance:**
  - `paths.WATCH_DEFAULTS = {"columns": 5}`, and `paths.watch_settings()` reads `machine.toml`'s `[watch]` table over it (`machine_settings()`, `paths.py:364`). `columns` is a whole number from 1 to 12. Another key in `[watch]` is refused, with `did_you_mean` and the known keys, like `[run] log` (`paths.py:135-145`).
  - It is the machine's only, never an errand file's or a work dir's `heimdall.toml`'s: it says how the developer's terminal reads, not what a study is.
  - `recipes/machine.template.toml` gains a commented `[watch]` table with `columns = 5` and one line saying what it does.
  - The developer's own `~/Himinbjorg/machine.toml` is not edited (`invariants.md`). Without a `[watch]` table, 5 holds.
- **Files:** `framework/runner/paths.py`, `framework/runner/watch.py` (the views read `watch_settings()` once, at construction), `recipes/machine.template.toml`, `tests/runner/test_paths.py`, `docs/live/live-view.md`; `docs/reference/` if `(cd framework && python3 -m runner.docs)` lists machine settings there.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_paths.py tests/runner/test_live.py`.
- **Seam:** `tests/runner/test_paths.py`, with `HEIMDALL_MACHINE` pointing at a scratch `machine.toml` (as `tests/conftest.py` sets it): no file gives 5; `[watch] columns = 3` gives 3; `columns = 0`, `columns = "5"` and `[watch] colums = 3` are refused, the last naming `columns`.
- **Blocked by:** P5.2.
- **Log:**
  - 2026-11-25: `paths.WATCH_DEFAULTS`, `paths.watch_settings()` (refusals: not a table; an unknown key with `did_you_mean`; a value not a whole number 1..12); `PlainView.__init__` reads it once (LiveView through `super().__init__`); the template's commented `[watch]`. The developer's machine.toml untouched. `runner.docs` lists no machine settings: nothing regenerated. Seam: none gives 5, `columns = 3` gives 3, `0` and `"5"` are refused, `colums` is refused naming `columns`. Check: test_paths, test_live, test_status 178 passed. Phase suite: 2861 passed, 1 failed: test_stack_build's template test. The stack build refuses a machine.toml table it does not know (`build_stack.MACHINE_TABLES`), so `[watch]` would have stopped it: `watch` added there, and the template's table moved after `[run]` (the order the test reads). test_stack_build 83 passed.
