# P5: a request, a session, a table

Verified when:
- the run path reads a frozen `RunRequest`, not `args`;
- the run orchestration lives in `session.py`;
- `_main` dispatches from a table;
- the listings' `--json` comes from one renderer.

## P5.1 `RunRequest` · M
- **Acceptance:**
  - `framework/runner/request.py` (rank 1) holds `@dataclass(frozen=True) class RunRequest`, with a field for each option the run path reads. The list is every `getattr(args, "<x>")` and `args.<x>` inside `build_plans`, `run_one`, `_runs`, `_cmd_run`, `queue_run`, `queue_sweep`, `background`, `refusals`, `stages_of` and the stages' `Context` (find them with an `ast` walk, written to the log). Each field has its type and default;
  - `RunRequest.of(args)` is the one place that reads `args`;
  - `build_plans(request, key)`, `run_one(request, key, …)` and the rest take the request. A caller that forged an `argparse.Namespace` to call them builds a `RunRequest` instead: `_planned` in `test_v3.py`, `act_on`'s remnants, `reproduce`, and `cluster` (`grep -rn "argparse.Namespace(" framework/runner/ tests/runner/`);
  - `dataclasses.replace(request, …)` is how a sweep or a queue member varies one field.
- **Files:** new `framework/runner/request.py`, `framework/runner/__init__.py`, `framework/runner/cli.py`, `framework/runner/stages.py`, `framework/runner/cluster.py`, and every test that forges a `Namespace` for these functions.
- **Check:** `grep -c "argparse.Namespace(" framework/runner/*.py` prints `0` for every file but the parser's own; `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`.
- **Seam:** `RunRequest.of(cli.parse(["run", "X", "-D", "a=b", "--rerun"]))` has `overrides == ("a=b",)` and `rerun is True`, and it is hashable (frozen). The existing run tests pass a request.
- **Blocked by:** P4.2.
- **Log:** 0cce997. The ast walk (args reads in build_plans, run_one, _runs, _cmd_run, queue_run, queue_sweep, background, refusals, stages_of, configure.configure, entry_fields, serials.approve) gave 30 fields: `framework/runner/request.py`. `of` folds `--rerun-since` into `rerun`. The mutations (from_configured, a look's queued_to and priority, cluster's stages=None) are `replace`; `from_configured` returns the request. Forged Namespaces in cli: 0 (but `cmd_help(topic=)`, the PASSED_ON namespace and `--plain`'s action); tests build `RunRequest`. `_ask_keep` moved to `cmd_run`, before the request. Found on the way: `cmd_plot` cleared `args.points`, so `plot --points` filtered nothing through the command (c719c96). Check: runner 2571, integration fast 206.

## P5.2 `session.py` · M
- **Acceptance:**
  - `framework/runner/session.py` (rank 4) holds the orchestration that `cli.py` holds at the end of round 04:
    - `build_plans`, `Planned`, `refusals`, `run_one`, `_runs`, `_cmd_run`'s body;
    - the queue's commands that round 01 left in `cli` (`queue_run`, `queue_sweep`, `resume_queue`, `cancel_run`, `forget_run`, `dispatch_run`, `prioritise_run` if a command);
    - `background`, `follow_worker` and `relaunch_entry`;
  - `cli` keeps the parser, `RunRequest.of`, the handlers that call `session`, and printing;
  - `session` never imports `cli`. Each helper both used (`run_ref`, `_begun`, `_answered`, `_with_option`) moves to `session`, or to `jobqueue` if it is a queue rule;
  - at `fc70439` these functions are about 930 of `cli.py`'s 4,333 lines (an `ast` walk, 2026-11-16), so `cli.py` loses at least the lines of what moves. The log records `wc -l` before and after.
- **Files:** `framework/runner/cli.py`, new `framework/runner/session.py`, `framework/runner/jobqueue.py`, `framework/runner/__init__.py`, and every test that patches a moved name (`grep -rln "cli\.\(build_plans\|run_one\|_runs\|queue_run\|queue_sweep\|resume_queue\|cancel_run\|forget_run\|dispatch_run\|background\|follow_worker\|relaunch_entry\)" tests/`): each one is re-pointed in the commit that moves the name.
- **Check:** `python3 -c "import ast,sys; t=ast.parse(open('framework/runner/cli.py').read()); print(sorted({n.name for n in t.body if getattr(n,'name','') in {'build_plans','run_one','_runs','queue_run','queue_sweep','resume_queue','background','follow_worker','relaunch_entry'}}))"` prints `[]`; `grep -n "from .cli import\|from . import cli\|import cli" framework/runner/session.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/integration/test_detached_runs.py tests/integration/test_gates_run_sweep.py tests/integration/test_gates_parallel.py` alone.
- **Seam:** the existing suites, unchanged but for where they patch. This is a move.
- **Blocked by:** P5.1.
- **Log:** cli.py 3807 → 2413 lines; session.py 1424 (73 names, the ast closure of what moves, locals excluded). Deviations: `session` is rank 5, not 4 (it imports `configure` and `stages`, rank 5); `relaunch_entry` and `resume_queue` stay in cli: they re-parse a recorded command line with cli's parser. cli calls `session.<name>`, never a from-import, so a test patching `session.X` reaches both. Renamed public: `run_command` (was `_cmd_run`), `begun`, `say_left`, `never_began`, `stage_list`, `worker_signals`. Tests re-pointed to `session.`. Check: runner 2571; slow three (detached, run_sweep, parallel) 23 passed.

## P5.3 `_main` from a table · S
- **Acceptance:**
  - each subparser is made with `set_defaults(handler=cmd_<name>)`, and `_main` calls `args.handler(args)`, keeping:
    - its `__complete` branch;
    - its `parse` error handling;
    - `_ask_keep`;
    - `expects_warning`;
    - the `HeimdallError` rendering;
  - the shell verbs (`refresh`, `quit`, `cd`) have a handler that says the shell handles them, as `cmd_shell_verb` does;
  - `grep -c "if args.command" framework/runner/cli.py` is under 5;
  - **the command set is the audit's** (Q2.1, the audit's 02 "The command set this file proposes"). A test, `test_the_command_set` in `tests/runner/test_one_cli.py`, asserts that the subparsers of `cli.parser()`, less the shell verbs `refresh`, `quit` and `cd`, are exactly these 32:
    - the audit's 30: `run`, `plot`, `stats`, `report`, `rank`, `overlay`, `diff`, `runs`, `cluster`, `status`, `show`, `log`, `tag`, `library`, `clean`, `check`, `ls`, `explain`, `help`, `context`, `docs`, `where`, `setup`, `tools`, `build`, `stack`, `image`, `bifrost`, `recognise` and `reproduce`;
    - and the aliases `watch` and `stop` (G7).

    At `fc70439` there are 38 `add_parser` calls (`grep -c 'add_parser("' framework/runner/cli.py`). Rounds 03, 04 and 05 bring them to 32. Round 10 renames `tag` in this set, if its word table moves the command;
  - `getattr(args, …)` goes (7.5: 143 at `fc70439`). A handler reads `args.<x>` for an option its own parser declares, and a shared path reads a `RunRequest` field (P5.1). A `getattr` stays only where one function serves parsers with different options, and each one left gets a comment naming them. `grep -c 'getattr(args' framework/runner/cli.py` is under 10.
- **Files:** `framework/runner/cli.py`, `tests/runner/test_one_cli.py`.
- **Check:** `grep -c "if args.command" framework/runner/cli.py` under 5, and `grep -c 'getattr(args' framework/runner/cli.py` under 10; `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_one_cli.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:** a test that every subparser of `cli.parser()` has a `handler` default, and that it is callable.
- **Blocked by:** P5.2.
- **Log:** `cli.HANDLERS`, given to each subparser by `parser()` (`set_defaults(handler=…)`) and to a passed-on command by `parse`; `_main` keeps complete, parse errors, `_ask_keep`, `expects_warning`, `opened` (run, status), `config_flags` and the head-to-head flag (plot, stats, report), then `args.handler(args)`. New handlers for what `_main` did inline: setup, where, bifrost, tools, ls, explain, context, stop, watch. `if args.command` 3; `getattr(args` 6 (each commented with the parsers it serves): 45 replaced where every parser reaching the function declares the option (an ast reach from HANDLERS). `config_flags` reads `vars(args)` once: it serves every flagged command's parser. `parse`'s getattr of `plain` was dead (--plain is taken out of argv first). `opened` takes `as_configured`. Tests: forged Namespaces are parses now (check, clean, report, run_sweep's args_for, which held the stale `set`); a handler is patched in `cli.HANDLERS`. Check: runner 2572; integration fast 206 (two plot-stage tests forged a Namespace for cmd_plot: parses now).

## P5.4 `--json` from one renderer · S
- **Acceptance:**
  - `house.render(rows: list[dict], columns: list[tuple[str, str]], *, as_json: bool, plain: bool) -> str`: a table on a terminal; JSON (one object per row, the columns' keys, non-finite numbers as null) with `--json`;
  - `status`, `runs`, `ls`, `library list`, `tools` and `stack status` each build `rows` and call it, and each takes `--json`. Each one's JSON keys are its table's column keys, written in the live doc;
  - the `--json` already on `show`, `diff` and `rank` is unchanged.
- **Files:** `framework/runner/house.py`, `framework/runner/cli.py`, `framework/runner/library.py`, `framework/runner/status.py`, `framework/runner/tools.py`, `framework/runner/doctor.py` (`stack_status`), `tests/runner/test_house.py`, `tests/runner/test_runs.py`, `tests/runner/test_status.py`, `tests/runner/test_library.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_house.py tests/runner/test_runs.py tests/runner/test_status.py tests/runner/test_library.py tests/runner/test_docs.py`.
- **Seam:** for each of the six commands, a test that `--json`'s output parses with `json.loads` and has a key per column; `runs --json` against a scratch registry of three entries.
- **Blocked by:** P5.3.
- **Log:** `house.render(rows, columns, *, as_json, plain, indent)`; each listing gives rows (`house.ls_rows`, `status_rows`, `runs_rows` over the selection `_listed` runs_listing shares, `library.list_rows`, `tools.folder_rows`, `doctor.stack_rows`), and its --json is render's. Deviation (V417): on a terminal `runs` and `status` keep their blocks, `ls` and `library list` their nesting; `tools` and `stack status` are render's tables. library and tools (ranks 3, 2) give rows; cli renders. `json` is a mode in NOT_PREFERENCES. Check: the listings' tests 992, runner 2577.
