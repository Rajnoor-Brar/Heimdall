# P4: the machine commands

Verified when `heimdall --help` lists neither `doctor` nor `make`, `status` has no `--stack`, and `stack doctor`, `stack status` and `build TARGET` do what the removed forms did.

**Found while planning (at `fc70439`):**
- **The `stack` forms are already there:** `cmd_stack` already handles `stack status` (with `--toml`) and `stack doctor` (with `--quick`, `--record` and `--matrix`), by hand from `args.rest`. `stack` is in `PASSED_ON`, which `parse` hands to the runner's own handler with the rest of argv (`parse`, `:3831-3832`), not to the shell.
- **`build` already does what `make` does:** `cmd_build` runs `make -C <work dir or Heimdall> --no-print-directory -j N <goals>`, its goals being the positional `targets` (default `all`). `cmd_make` runs the same line without `-j`.

So this phase deletes and re-points; it builds no new command.

## P4.1 `doctor` and `status --stack` go · XS
- **Acceptance:**
  - the `doctor` subparser (`fc70439:399-406`), `cmd_doctor` and its `_main` branch are deleted, and `stack doctor` is the one form;
  - `status --stack` (`:230`) and its branch in `cmd_status` are deleted, and `stack status` is the one form;
  - each text naming `heimdall doctor` or `status --stack` names `heimdall stack doctor` or `heimdall stack status`: `doctor.py:1`, `:73`, `:162` and `:180`, and the rest found by `grep -rn "heimdall doctor\|status --stack\|\"doctor\"" framework/ gjallarhorn.sh docs/rules/ AGENTS.md`;
  - `cmd_stack`'s hand parsing stays as it is: turning it into a subparser group is not in the audit.
- **Files:** `framework/runner/cli.py`, `framework/runner/doctor.py`, `framework/runner/complete.py`, `docs/reference/commands.md` (regenerated), `tests/runner/test_doctor.py`, `tests/runner/test_stack.py`, `tests/runner/test_status.py`, `tests/runner/test_complete.py`.
- **Check:** `grep -rn "heimdall doctor\|status --stack" framework/ gjallarhorn.sh` prints nothing; `framework/bin/run --help | grep -cw doctor` prints `0`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_doctor.py tests/runner/test_stack.py tests/runner/test_status.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:**
  - `parse(["doctor"])` is refused by argparse, and `parse(["status", "--stack"])` too;
  - `cmd_stack` with `rest=["doctor", "--quick"]` reaches `doctormod.main(quick=True, …)`, patched to record its arguments.
- **Blocked by:** P3.2.
- **Log:** df8410a. `doctor` and `status --stack` gone; `cli.MOVED` hints `heimdall stack doctor` for `doctor`. Seam `test_the_machine_commands_live_under_stack_and_build`. V416.

## P4.2 `make` goes · XS
- **Acceptance:**
  - `make` is deleted from the parser (`:430`), from `PASSED_ON` and from `cmd_help`'s passed-on topics (`:4004`). `cmd_make` and its `_main` branch are deleted;
  - `build`'s `targets` help becomes `"make goals: all (the default), docs, or one source, <path>/<X>.exe or <path>/<x>.so"`;
  - each text naming `heimdall make` names `heimdall build`: `docs.py:3` and `:306`, `knowledge.py:153` (it is written into `docs/MAP.md`, so regenerate), `cli.py`, and the rest found by `grep -rn "heimdall make" framework/ gjallarhorn.sh docs/rules/ AGENTS.md`;
  - **the index's regeneration command stays** `(cd framework && python3 -m runner.docs)`, which needs no CLI.
- **Files:** `framework/runner/cli.py`, `framework/runner/docs.py`, `framework/runner/knowledge.py`, `framework/runner/complete.py`, `docs/reference/commands.md` and `docs/MAP.md` (regenerated), `tests/runner/test_stack_build.py`, and any test of `cmd_make` (`grep -rln "cmd_make\|\"make\"" tests/runner/`).
- **Check:** `grep -rn "heimdall make" framework/ gjallarhorn.sh docs/rules/ AGENTS.md docs/MAP.md` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stack_build.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:** `cmd_build` with `targets=["docs"]`, `framework=True` and `plan=True` reaches `os.execvp` (patched to record) with `make -C <heimdall> --no-print-directory -j N -n docs`.
- **Never:** let a test reach a real `make` (`invariants.md`: it rebuilds the machine's apps).
- **Blocked by:** P4.1.
- **Log:** df8410a. `make` gone (hint `heimdall build`); build help names its goals. Recipe comments renamed (the stack hashes parsed recipes, not comments). Check: P4 tests 771 green.
