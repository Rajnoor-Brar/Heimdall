# `HEIMDALL_MACHINE`

Read in one place, `paths.py` (4 lines: `MACHINE_VAR` and its readers); exported by `env/heimdall_env.sh` (16), `gjallarhorn.sh` (9), `launch.sh` (1), `env/devtools.sh` (1), `framework/bin/heimdall` (1), `recipes/` (bootstrap, build_stack, machine.py, the templates, the container def, the Mac build: 13), `shellrc.py` (3); the tests' `conftest.py` (3) and `support.py` (2), and 21 test files; 9 docs pages.

| # | Touch point | Assumes | Changed by | A test that fails today once built |
|---|---|---|---|---|
| M1 | `paths.py` `MACHINE_VAR` and `himinbjorg()` | one name | P1.3: `HIMINBJORG`, else `HEIMDALL_MACHINE` said once as retired | `test_paths`: with only the old name set, Himinbjorg is found and the retirement said once |
| M2 | `env/heimdall_env.sh`, `gjallarhorn.sh`, `launch.sh` | export one name | P1.3: both exported for the release | `test_shellrc` / `test_setup` |
| M3 | `shellrc.py:3 lines` | the rc block names the old variable | P1.3: a new block writes the new one; a block on disk is not edited (invariants) | `test_shellrc` |
| M4 | `recipes/*` | the old name | P1.3 | `test_bootstrap`, `test_bifrost` |

The sweep counts 116 lines repo-wide (`git grep -c HEIMDALL_MACHINE`); 52 tracked files at round 46's writing.
