# P4: the runs command

Verified when `runs` takes every action as a flag on a `JOB`, `watch` and `stop` are aliases of `runs -w` and `runs -s`, and a job is named one way everywhere.

## P4.1 `runs`' flags and one `JOB` type · M
- **Acceptance:**
  - one argparse type, `job_ref`, parses `N`, `pid:N` and `id:<tail>`; its help is written once (a module constant), and every option that names a job uses `metavar="JOB"`, `run --queued-to` among them;
  - `runs` takes, in its one mutually exclusive group:
    - `-w/--watch [JOB]` (no JOB: the latest live job) with `--file EVENTS.JSONL`;
    - `-s/--stop [JOB]` (no JOB: your only running job, as today) with `--hold` and `--no-wait`;
    - `--cancel`, `--forget`, `--dispatch`, `--prioritise`, `--resume`, `--again`, `--resume-queue` and `-i` (each JOB);
    - `--jobs JOB M`;
  - `cmd_watch` and `cmd_stop` become `watch_job(entry, …)` and `stop_job(entry, …)` over a resolved entry; the config target, `--pid` and `-i` on `watch` and `stop` are gone;
  - **the watch sockets are asked once** (the audit's 7.2): `stop_job` takes the entry and the live answer that `run_ref` already got, instead of asking `house.live_runs` again (today `running_at` → `run_ref`, `cli.py:2727-2771`, and then `cmd_stop`'s `live_runs`, `:1624`);
  - **every hint and docstring naming an old form names the new one,** in the alias form, which stays (`heimdall watch JOB`, `heimdall stop JOB`, with `pid:N` for a pid):
    - `--pid N` → `pid:N`; `watch -i N`, `stop -i N` → `watch N`, `stop N`; a config target → a JOB;
    - `runs --forget` on a queued job → `runs --cancel` (Q3.2), while `--forget` on a paused or ended one stays;
    - at `fc70439`: `cli.py:660`, `:1407`, `:1423` (cancel), `:1537-1538`, `:1590`, `:1617-1652` (`cmd_stop`'s docstring and refusals), `:2775`, `:2803-2807`, `:2896`, `:2915`, `:3082` (the docstring: a queued job is cancelled), `:3113`, `:3215-3216`, `:3260`, `:3271`; `house.py:540`, `:669`, `:775` (cancel), `:777-778`;
    - `heimdall watch --file` (`events.py:29`, `:32`, `watch.py:781`, `paths.py:97`) is still valid through the alias, and stays.
- **Files:** `framework/runner/cli.py` (the parser at `:278-316`, `:361-367`; `cmd_watch`, `cmd_stop`, `cmd_runs`, `run_ref`, `running_at`, and the hints above), `framework/runner/house.py` (the hints above), `docs/reference/commands.md` (regenerated), and every test using an old form: `tests/runner/test_runs.py`, `test_live.py`, `test_queue.py`, `test_detach.py`, `test_plot.py`, `test_workdirs.py`, `test_complete.py` (the shell's completion lists options), `tests/integration/test_detached_runs.py`, `test_gates_parallel.py` (find any others with `grep -rln '"watch"\|"stop"\|--pid\|--forget' tests/`).
- **Check:**
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py tests/runner/test_live.py tests/runner/test_complete.py tests/runner/test_docs.py`, and the slow integration tests named in Files alone after it: `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/integration/test_detached_runs.py tests/integration/test_gates_parallel.py`;
  - `grep -c "N, pid:N or id:<tail>" framework/runner/cli.py` prints `1`;
  - `grep -n 'metavar="RUN"' framework/runner/cli.py` lists only `diff`'s Run arguments;
  - `grep -rn -- "--pid\|watch -i\|stop -i\|watch CONFIG\|stop \[CONFIG" framework/runner/ gjallarhorn.sh` prints nothing;
  - `grep -rn "runs --forget" framework/runner/` lists only hints on paused or ended jobs, each read and named in the log.
- **Seam:**
  - a parser test that parses each flag once and asserts the handler that is called;
  - the existing watch and stop tests rewritten onto `runs -w` and `runs -s`;
  - a test that `runs -s 1`, against a scratch registry and a fake watch socket of the real `house.live_runs` shape, calls `house.live_runs` once (patched to count).
- **Blocked by:** P3.3.
- **Log:**
  - 2026-11-25:
    - `cli.job_ref`, `job_form`, `JOB_FORMS` and `JOB_HELP` are added, and every option naming a job takes `metavar="JOB"`.
    - `runs` gains `-w`, `-s` (`--file`, `--hold` and `--no-wait` refused without them) and `--jobs JOB M`.
    - `watch_named` and `stop_named` replace `cmd_watch` and `cmd_stop`. `watch_job` (was `follow_job`) and `stop_job(entry, found, …)` take a resolved job.
    - `job_at` replaces `running_at`, and `positional_ref` is gone. `run_ref(ref, live)` asks the watch sockets once.
    - Hints in cli.py and house.py now say `pid:N`. The completion kinds are moved over, and the tests rewritten.
  - Checks, all run:
    - targeted: `test_runs`, `test_live`, `test_complete`, `test_docs`, `test_detach`, `test_queue`, `test_plot`: 1058 passed;
    - `grep -c "N, pid:N or id:<tail>" cli.py` → 1;
    - `metavar="RUN"` remains only on `diff`'s two Runs (cli.py:392-393);
    - the `--pid`, `watch -i`, `stop -i` and config-target grep prints nothing;
    - `runs --forget` remains in house.py:777 (a pause's line), cli.py:2830 (a resume's hint) and `forget_run`'s docstring, all pauses.
  - `runs -s 3` and `stop pid:N` each ask `house.live_runs` once (`test_watch_and_stop_reach_a_job_by_every_form_and_ask_the_watch_sockets_once`).

## P4.2 `watch` and `stop` as aliases · XS
- **Acceptance:**
  - `heimdall watch [JOB] [--file F] [--plain]` runs exactly `runs -w`, and `heimdall stop [JOB] [--hold] [--no-wait]` runs exactly `runs -s`;
  - each alias's help says which `runs` form it is;
  - `gjallarhorn.sh`'s completion offers JOBs for both.
- **Files:** `framework/runner/cli.py`, `framework/runner/complete.py`, `tests/runner/test_complete.py`, `tests/runner/test_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py tests/runner/test_complete.py -k "alias or watch or stop"`.
- **Seam:** a test that `watch 3` and `runs -w 3` call `watch_job` with the same entry and options, and the same for `stop`.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-25:
    - Each alias's help now begins with its `runs` form ("heimdall runs -w [JOB]: …", "heimdall runs -s [JOB]: …").
    - `test_the_alias_watch_and_stop_call_what_runs_w_and_runs_s_call` shows that `watch`/`runs -w` and `stop`/`runs -s` make the same `watch_named` and `stop_named` call, with or without a JOB, `--file`, `--hold` or `--no-wait`.
    - The completion of JOBs for both came with P4.1.
    - The test found a P4.1 bug: argparse applies a type to a string `const`, so a bare `runs -w` or `runs -s` was refused. The const is now `True`, which means none named.
  - Check: `pytest tests/runner/test_runs.py tests/runner/test_complete.py -k "alias or watch or stop"`: 13 passed. Then `test_runs`, `test_live`, `test_complete`, `test_docs`, `test_detach`, `test_queue` and `test_flags`: 858 passed.

## P4.3 `refuse_unreachable(entry)` · XS
- **Acceptance:**
  - one function refuses a cluster submission, a job of another PID namespace and a job of a newer Heimdall, each in one text;
  - `stop_job`, `running_at`, `set_jobs` and `dispatch_run` call it, and their own copies are gone.
- **Files:** `framework/runner/cli.py`, `framework/runner/jobqueue.py`, `tests/runner/test_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py -k unreachable`, and `grep -c "another PID namespace" framework/runner/*.py` prints `1` for its one file.
- **Seam:** one test per refusal, through `stop_job`.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-25:
    - `cli.refuse_unreachable(entry, shown, hello, act=, signal_it=)` refuses, each in one text:
      - a cluster submission;
      - with `act`, a newer Heimdall's entry;
      - with `signal_it`, a worker of another PID namespace, read from its entry or from its greeting.
    - `stop_job`, `job_at` (was `running_at`), `set_jobs` and `dispatch_run` call it, and their copies are gone:
      - `dispatch_run` passes `signal_it=False`, since an ask file reaches a worker without a signal;
      - `job_at` passes `act` and `signal_it` only to stop, since watching changes nothing.
    - `OTHER_NAMESPACE` and `other_namespace()` hold the namespace text and test, and the watch's `q` and `p` keys say that same text.
  - Checks:
    - `pytest tests/runner/test_runs.py -k unreachable`: 3 passed;
    - `grep -c "another PID namespace"`: cli.py 1. The 3 in runs.py are its listing's place word (`NAMESPACE`, "in another PID namespace"), and the 1 in events.py is a socket-name docstring. Neither is a refusal.
  - The full fast suite after P4: 2830 passed, 11 skipped.
