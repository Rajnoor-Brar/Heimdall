---
id: live-overhaul
summary: Heimdall 3 is built beside today's code on the branch overhaul: its venv, its tree framework3/, its tests tests3/
affects: runner, verify
---

# The overhaul, while it is built

**Now holds:**
- Design 31 is built on the branch `overhaul`, in the worktree `~/Github/Heimdall-3`. Today's `framework/` and `tests/` run there as on `main`, untouched until the switch.
- The new packages live in a venv of their own, `<Himinbjorg>/venv3`, on the base's Python and seeing the base's packages. `env/overhaul.sh --sizes` resolves `recipes/config/overhaul.txt` and prints each wheel's size from PyPI without fetching; `env/overhaul.sh` makes the venv; `venv3/bin/python env/overhaul_probe.py` checks the five facts the design leans on (CURVE, SQLite ≥ 3.45, fastavro's zstandard levels, zstd Parquet, uvloop). The base and its lock are not touched until the merge.
- The new tree is `framework3/`: `core/` (primitives, logging, errand, tools, execution, offices, watcher, ui, cli), `painter/`, `plots/`, `documents/`, `stats/`, `reports/`, `utilities/`, `standard/`. Its ranks are pyproject.toml's `[tool.importlinter]` contracts, checked by `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports` and by `tests3/test_isolation.py`; nothing in it imports today's `runner`.
- Its tests are `tests3/`, run alone with the stack loaded: `taskset -c 0-5 nice -n 10 ~/Himinbjorg/venv3/bin/python -m pytest -q tests3`. They write only `<Himinbjorg>/forge/scratch/v3/` (roots, basetemp, hypothesis database), never the old suite's `forge/scratch/`.
- `core.execution.initiator.initiate` is design 01's initiator, steps 1–6, with nothing yet to call it: it plans, writes a Run's `configs/` (today's `config/` snapshot, staged in `configs.new/`), its `live/work.db` (a relaunch adds to the last one, its history kept) with `meta.id_widths`, `logs/<attempt>/` and the attempt's `begin` line in `logs/attempts.jsonl`, and on Slurm the CurveZMQ keys in `run/keys/` (0600). It refuses while a last launch may be live. Starting the overseer and handing over are round 62's.
- `core/logging/` holds design 03's logstreams with no staff yet to write them: `Stream` (a file's one writer), `capture` (a tool's output into records and its tail), `read` (any of `.avro`, `.parquet`, `.log`, `.log.zst`, merged in order), `pack` (`python -m core.logging.pack <records> --attempt N --point P`, ARCHIVE's Parquet), and `costs` (each packaging level's bytes and µs a record, measured; `python -m core.logging.costs` measures again).
- `pytest-textual-snapshot` is not yet pinned: its release pins pytest below 9, under the base's 9.1.

**Decisions:** none yet.

**Stable pages need:** nothing until the merge; then `verify` names `tests3` and the runner's page is rewritten for `framework3/`.
