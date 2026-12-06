# P7 · Delphes: `hadd` (design 22 P6)

**P7.1** (S). [22 P6](../../design_plans/22_shards/P6_delphes.md) whole:
- an `hadd` merger folder;
- Delphes's `[shard]` with `handler = "hadd"` and `append = {}` (a `stack` is refused);
- Delphes's `[copies] merge = "hadd"`;
- the entries count check.

- Acceptance: a Delphes fixture with 2 shards and with 2 copies, each merged, entries summed; `stack` refused naming the tool. If the slow suite's Delphes fixture needs the stack's ROOT, the test is marked slow.
- Check: `python -m pytest -q tests/runner/test_mergers.py -k hadd`; `python -m pytest -q -m slow -k delphes`.
- Files: `framework/tools/hadd/tool.toml` (new), `framework/tools/delphes/tool.toml`.
- Blocked by: P4.
- Log:
  - 2026-12-06: built. `framework/tools/hadd/tool.toml` (a merger, `hadd -f {partial:output} {shards}`, `stack:root`); Delphes's `[shard] handler = "hadd"`, `append = {}` and `[copies] merge = "hadd"`; a copies' merge checks its count against the producer (`tools_argv._argv`). Checks: `tests/runner/test_mergers.py -k hadd`; the slow `tests/integration/test_generators_p4.py -k delphes` (copies and shards, entries summed). The commit's message gives the results.
