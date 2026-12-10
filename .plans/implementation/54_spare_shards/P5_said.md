# P5 · Said, not hidden

**Acceptance**
- **`heimdall status` and `heimdall runs`:** a point with a quorum counts as `20/20 (+5 spare)`, and a stopped spare is
  shown as `spare`, never as `failed`. `heimdall runs <A>/<E>/<R>` lists a merged point's spares.
- **The method record of a drawn merged curve** (the engine's own record) names the merged shards and the dropped ones.
- **The live doc** is complete:
  - **Now holds:** the setting, the quorum, the record, the counts.
  - **Decisions:** V592.
  - **The physics caution:** dropped seeds are chosen by run time, so they may not be a random sample; compare against
    one run with `spares = 0`.
  - **Stable pages need:** scale, identity, run-flow, slurm.

**Files**
- `framework/runner/house_status.py`
- `framework/runner/cli_runs.py`, at its 800-line cap: any growth goes into a helper module.
- The plot's method record (find it with `grep -rn "method" framework/plot | grep -i record`).
- `docs/live/spare-shards.md`

**Check**
```
python -m pytest -q tests/runner/test_status.py tests/runner/test_runs.py tests/runner/test_docs.py tests/runner/test_sizes.py
```
Seam: a Run's folder made by P3's test, read by the commands.

Blocked by: P3

## Log
- 2026-12-08: done; see 00_Plan.md Progress and Implementation_Notes.md.
