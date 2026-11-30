# Implementation Issues

Each finding left open: its output, its step, and what it blocks.

## 2026-11-30, P4.1 blocked (resolved the same day: the developer ordered the page's edit, Implementation_Notes): `fileio.py` needs a row in a stable page that is full

**Step:** P4.1 (`framework/runner/fileio.py`, rank 0). The module and its test are written, uncommitted in the tree (`fileio.py`, `tests/runner/test_fileio.py`, `fileio` in `RANKS`); `test_fileio.py` passes.

**The failure:** `tests/runner/test_docs.py::test_the_rank_table_is_the_runners` holds the rank table of `docs/stable/internals/runner.md` to `RANKS`:

```
E       AssertionError: assert {'errors': 0,...hema': 0, ...} == {'errors': 0,...hema': 0, ...}
E         Right contains 1 more item:
E         {'fileio': 0}
```

A row for `fileio.py` is a stable page's edit, which this round's Never forbids; and the page is at its size cap, 12,000 bytes (`test_docs`'s one-subject check: `assert 12218 <= 12000` with a row added), so a row also needs words cut from its prose.

**Blocks:** P4.1–P4.4, P5.1, P6.1, P6.2, P6.4, P8.1, P8.2 (each writes or reads through `fileio`).

**What would unblock it** (the developer's): an order to edit `runner.md` (a row, and about 60 bytes cut, or the page split); or `fileio`'s functions placed in an existing rank-0 module instead of a new one.
