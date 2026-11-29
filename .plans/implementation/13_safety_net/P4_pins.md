# P4: what no test pinned (I-196, I-124)

No live doc: tests only. These tests change nothing an identity hashes, and P4.1 must not.

## P4.1 An identity's hash and a seed's value (S)
- **Acceptance:**
  - a test calls `identity.identity(parts)` on three fixed `parts` dicts and asserts their hex strings: a minimal one, one with nested lists, and one with a `Path` and a float, since `default=str` and `sort_keys` matter;
  - it asserts `seed_of`, and `seed_basis` where it is pure, for fixed inputs: the generator rule, a manual seed and the random rule's range;
  - the values are taken once from `HEAD` by hand, written in the test, with a comment naming the invariant (an identity change is the developer's to order).
- **Files:** `tests/runner/test_identity_golden.py`.
- **Check:** `python -m pytest -q tests/runner/test_identity_golden.py`.
- **Seam:**
  - mutate by hand, on a scratch copy (`git archive HEAD` into `forge/scratch/r13/`): drop `sort_keys`, then change `seed_of`'s formula;
  - each mutant must fail the new test. Write both runs in the log, and never mutate the checkout.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `2f56de5`: `identity()` over three fixed parts (minimal; nested lists and a manual seed; a `Path` and a float), patched in through `identity_parts`, key order shuffled too; `seed_of` at threads 1 and 4 and a `(1, 1000)` range. `seed_basis` is not pinned: over real plans it hashes the generators' binaries, and with none it is the identity. Values taken at `b26b0c1`. Mutants in `forge/scratch/r13/` (`git archive HEAD`): `sort_keys` dropped failed the hex test; `seed_of` reading 13 hex digits failed the seed test. Check: 6 passed.

## P4.2 `wait_turn`'s two exits (S)
- **Acceptance:**
  - a test drives `jobqueue.wait_turn` to "<to>'s entry is gone: its turn" (`jobqueue.py:172-174`), and another to "<to> left the queue and was its head: its turn" (`:185-187`);
  - each asserts it returns within a bound (2 × `QUEUE_POLL`), with a real `RunEntry` written by `runs.begin` in the scratch registry, and `QUEUE_POLL` patched small.
- **Files:** `tests/runner/test_queue.py`.
- **Check:** `python -m pytest -q tests/runner/test_queue.py`.
- **Seam:** review D's mutants: each `break` made `continue`, on a scratch copy. Each test must fail, by its bound, on its mutant. Write both in the log.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `9b17e9f`: one parametrised test, the predecessor's entry file removed / `left_queue` with no `queued_to`; `QUEUE_POLL` 0.25 s, bound 0.5 s. Mutants (each `break` → `continue`, in the scratch copy): each failed its own case by the bound, the other passing. Check: 2 passed.

## P4.3 Real fakes; the gate's dead branches (XS)
- **Acceptance:**
  - `tests/runner/test_plot.py:1234-1249`'s `SimpleNamespace` errand, figure and configurations become the real types (`config_model.Errand`, `Figure` and `Configuration`, built as the nearest other test builds them), with the test's meaning kept;
  - `test_gates_p1.values` loses its `Histo` and `Profile` branches, since the references hold only `Estimate` objects (review E). An unknown type raises `TypeError` naming it.
- **Files:** `tests/runner/test_plot.py`, `tests/integration/test_gates_p1.py`.
- **Check:** `python -m pytest -q tests/runner/test_plot.py -k compare`, then `-m slow tests/integration/test_gates_p1.py -k legacy`.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `7fffe80`: the compare test's errand is `parse(raw(plot=…))`, its figure a `plot_figures.Figure`, its configurations `replace(errand.pick(None), key=…)`; `test_gates_p1.values` reads estimates alone and raises `TypeError` naming any other type. Check: `-k compare` 3 passed; `-m slow test_gates_p1.py -k legacy` 2 passed (no reference met the TypeError).

## P4.4 The figure paths no test covers (M)
- **Acceptance:** a test each, at `derive.scan_value` with small YODA files written by `yoda` in `tmp_path`:
  - `entries` with no glob: from `/RAW/_EVTCOUNT`;
  - `entries` with a glob: from the raw twin, and its refusal when there is none;
  - `integral` and `mean` of a histogram, and of an estimate;
  - `sigma`, and its refusal with no `/_XSEC`.

  And:
  - `projection-y` of a 2D object, against sums written by hand;
  - the sheet's three refusals (`plot.sheet`, `plot.py:442-485`): a page cell naming no page drawn, a table page naming none, and a layout `ValueError`, each said as its line and the figure skipped.
- **Files:** `tests/runner/test_derive.py` (new); `tests/runner/test_layout.py` or `test_plot.py` for the sheet.
- **Check:** `python -m pytest -q tests/runner/test_derive.py tests/runner/test_layout.py`.
- **Seam:** `scan_value` and `derive`'s op function; `plot.sheet` with real `Figure` and `Page` values.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `884597d`: `tests/runner/test_derive.py` (7: entries with and without a glob and both refusals, a histogram's and an estimate's integral and mean, sigma and its refusal, projection-y of a Histo2D and of its estimate, and its 1D refusal); `test_layout.py` the sheet's three refusals with real `Figure`, `Page` and errand (the layout's ValueError from `pdfinfo` on a file that is no PDF). A mutant (`projection-y` summing the wrong axis) failed both projection cases. Check: 13 passed. Phase suite: 2968 passed, 3 skipped.
