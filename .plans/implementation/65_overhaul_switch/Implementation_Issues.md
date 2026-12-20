# Round 65 · Implementation Issues

Each finding left open: the command, its output, and what it blocks.

- **2026-12-21 · P10d2 · neither conftest gives a test a scratch `HOME`.** `tests3/conftest.py` and `tests/conftest.py` set the `HEIMDALL_*` roots but not `HOME`, so a test that runs code reading `Path.home()` (the shell block's `rc_files`, `bifrost --shell`) writes the user's own files. It happened once this round (Implementation_Notes, P10d2: `~/.bashrc` and `~/.zshrc` restored). Blocks nothing; the fix belongs to P10e1's union conftest: `HOME` set to a scratch home for every test, a test asserting it.
