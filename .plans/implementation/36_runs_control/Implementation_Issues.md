# Round 36: implementation issues

- **2026-12-02, found by rounds 25–35's review (mypy, not this round's checks):** `framework/runner/runs.py:722` (`e2e6d18`): `Item "None" of "Queue | None" has no attribute "joined"  [union-attr]`, in the grand queue's sort, `e.queue.joined`. `~/Himinbjorg/devtools/bin/mypy` exits 1 on it. For this round's review.
