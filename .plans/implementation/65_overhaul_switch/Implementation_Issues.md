# Round 65 · Implementation Issues

Each finding left open: the command, its output, and what it blocks.

- **2026-12-21 · P10d2 · neither conftest gives a test a scratch `HOME`.** `tests3/conftest.py` and `tests/conftest.py` set the `HEIMDALL_*` roots but not `HOME`, so a test that runs code reading `Path.home()` (the shell block's `rc_files`, `bifrost --shell`) writes the user's own files. It happened once this round (Implementation_Notes, P10d2: `~/.bashrc` and `~/.zshrc` restored). Blocks nothing; the fix belongs to P10e1's union conftest: `HOME` set to a scratch home for every test, a test asserting it.
- **2026-12-21 · P10d3 · I-297 (proposed) · what `run` carries no more until round 66.** `run --keep`, `--restat`, `--redraw` (V697): the late stages take no flag from a launch. `[errand].sweep_runs`: the new `run` launches one configuration; a sweep's configurations are each a `heimdall run CONFIG <cfg>`. A `[heimdall]` key setting a refused flag (`journal`, `logs`, `keep`, `queued_to`, `priority` were preferences) is refused with the inventory's reason; round 66 gives `keep` back with the late stages' flags. Blocks nothing in this round; for round 66's plan.
