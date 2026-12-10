# P1 · The setting: `spares` read, checked and planned

**Acceptance**
- `spares = K` (an int ≥ 0, inherited) is accepted on `[errand]` and on a configuration, beside `shards` or
  `shard_events`.
- `spares` without a split is refused, naming the key: "spares need a plain split (shards or shard_events)".
- `spares > 0` with unequal shard sizes is refused, with a hint naming an `events` that divides evenly.
- `tools.units` gives a unit N + K shards, `shard<N+1>` … `shard<N+K>`, each of the shared size. Shard k ≥ 2 gets k in
  its generators' `replica` part, as now (`tools.py:567-574`).
- `Unit` gains `quorum: int` (N; 0 when there are no spares).

**Files**
- `framework/schema/run.toml`: `[errand.spares]` and `[cfg.spares]`, beside `shard_events`.
- `framework/schema/run.schema.json`: by `make schema`, never by hand. That target only regenerates the schema, it
  builds nothing.
- `framework/runner/config.py`: `_split` (`config.py:452`) and the Configuration at `config.py:502-525`.
- `framework/runner/config_model.py`: the `spares` field beside `shard_events` (`:291`).
- `framework/runner/tools.py`: `Unit`, `units`.
- `docs/live/spare-shards.md`: new, id `live-spare-shards`, affects `scale`, `identity`, `run-flow`, `slurm`.

**Check**
```
python -m pytest -q tests/runner/test_config.py tests/runner/test_tools.py tests/runner/test_schema.py tests/runner/test_docs.py
```
Seam: `config.load` of a fixture errand written in the test's scratch, and `tools.units` on its points.

Blocked by: —

## Log
- 2026-12-08: done; see 00_Plan.md Progress and Implementation_Notes.md.
