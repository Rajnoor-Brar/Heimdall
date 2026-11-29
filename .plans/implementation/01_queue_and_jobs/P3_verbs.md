# P3: one verb, one effect

Verified when a test walks the audit's 3.7 table (each state against each verb) and finds every offered verb done and every other refused with its way on.

The table this phase builds (the audit's 3.7, as decided):

| State | `stop` | `cancel` | `forget` | `dispatch` | `prioritise` | `resume` | `again` | `watch` | `jobs` |
|---|---|---|---|---|---|---|---|---|---|
| running | ends it cleanly; followers start (`--hold`: held) | refused → stop | refused | refused | refused | – | refused | yes | yes |
| queued, held | refused → cancel | ends it unrun; followers move up | refused → cancel | starts it now | to second place | – | – | refused | – |
| paused | refused → resume or forget | – | out of the current list, entry kept | – | – | yes | – | refused | – |
| failed, stopped, lost, cancelled | – | – | out of the current list | – | – | – | yes (not cancelled) | – | – |

## P3.1 `cancel` · S
- **Acceptance:**
  - `runs --cancel JOB` writes the `cancel` ask (the ask word `forget` is renamed `cancel` in `runs` and `wait_turn`); the waiter ends `cancelled` with `left_queue`, and its follower moves up as `forget` does today;
  - SIGINT on a waiting worker does the same (it no longer holds followers);
  - `runs --forget` on a queued or held job is refused with the hint `heimdall runs --cancel JOB`; the cancelled job ends with verdict `cancelled` (already in `runs.STATES`); old `forgotten` entries are read as today.
- **Files:** `framework/runner/runs.py` (`STATES`, `RunState`), `framework/runner/jobqueue.py` (`wait_turn`, `ask_cancel`), `framework/runner/cli.py` (`cancel_run`, and `forget_run` for the list only), `framework/runner/house.py` (the state's style), `tests/runner/test_queue.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py -k "cancel or forget"`.
- **Seam:** `wait_turn` through `test_queue.py`, and `cancel_run` against a scratch registry.
- **Blocked by:** P1.3.
- **Log:** 2026-11-25. The `cancel` ask (`runs.QUEUE_ASKS`), `jobqueue._cancelled` for the ask and for a SIGINT (verdict `cancelled`, `left_queue`, code 2), `cli.cancel_run` and `runs --cancel`; `--forget` refuses a queued or held job with the hint. The sweep's own asks (a worker that never began, a chain cut short) cancel too; the listing's queued line and `_begun`'s hint name `--cancel`. Adapted: `runs --cancel` is new (the plan's "`runs --cancel JOB` writes" assumed it). Checks: `test_queue.py -k "cancel or forget or interrupt"` 5 passed (new: a follower moves up, an interrupt cancels and holds no one); `test_queue.py`, `test_runs.py`, `test_live.py`, `test_docs.py` 762 passed.

## P3.2 `stop`: a running job only, followers start unless held · S
- **Acceptance:**
  - a job that ended `stopped` gives its turn (`RunState.gives_turn`); "paused and forgotten" still holds;
  - `stop` with `--hold` writes a `hold` ask to each job whose `queued_to` is the stopped job, before it signals; a waiter on a `hold` ask becomes `held` until dispatched;
  - `stop` on a queued or held job is refused with the hint `heimdall runs --cancel JOB`.
- **Files:** `framework/runner/runs.py`, `framework/runner/jobqueue.py`, `framework/runner/cli.py` (`cmd_stop`), `tests/runner/test_queue.py`, `tests/runner/test_live.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py tests/runner/test_live.py -k stop`.
- **Seam:** `cmd_stop` with `os.kill` patched to record its calls (never to signal), against a scratch registry and a fake watch socket of the real `house.live_runs` shape. The test asserts that the `hold` asks were written before the recorded kill.
- **Blocked by:** P3.1.
- **Log:** 2026-11-25. `stopped` is in `runs.GIVES_TURN` (`HOLDS` gone; `holds` is a forgotten pause alone); the `hold` ask (`runs.QUEUE_ASKS`, `jobqueue.ask_hold`, `followers_of`), which `wait_turn` keeps until a dispatch, cancel or `behind`; `heimdall stop --hold` writes it to each direct follower before the SIGINT; `stop` and `running_at(…, "stopped")` refuse a queued or held job with the `--cancel` hint. Adapted: the decision log's `runs -s JOB --hold` is `heimdall stop --hold`, the command that stops (`runs` has no `-s`). Checks: `test_queue.py test_live.py -k stop` 8 passed; with `test_runs.py`, `test_house.py`, `test_docs.py` passed.

## P3.3 `offered` and `act_on` from one table · S
- **Acceptance:**
  - one table `VERBS = {state: ((key, verb, handler), …)}` drives the prompt's keys, its words and what each key does; `offered` and `act_on` read it and hold no state chain;
  - the keys: `w` watch, `s` stop, `c` cancel, `f` forget, `d` dispatch, `p` prioritise, `r` resume, `a` again, `j` jobs, `q` quit;
  - `act_on` calls the handlers directly, with no `argparse.Namespace` built for them.
- **Files:** `framework/runner/cli.py` (`offered`, `act_on`, `cli.py:2973-3039`), `tests/runner/test_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py -k "verb or offered or prompt"`, and `grep -n "argparse.Namespace(" framework/runner/cli.py` finds none in `act_on`.
- **Seam:** one parametrised test over the table above: for each state, an entry of that state (built with `RunEntry.parse`), each verb's handler called, and the outcome, done or refused with its hint, asserted. The old `test_the_prompt_offers_dispatch_stop_and_forget_for_a_queued_run_and_watch_waits_its_turn` is replaced by it.
- **Blocked by:** P3.2.
- **Log:** 2026-11-25. `cli.VERBS` (a row per prompt state: each key, verb, typed word and handler), `prompt_state`, `offered` (the row's keys, then `q`), `act_on` (the row's handler, called as `handler(entry, number, plain, line_reader)`). `cmd_watch` and `cmd_stop` now find the job and call `follow_job` and `stop_job`, which the handlers call too. `--cancel` and `--hold` registered (completion's kinds, `NOT_PREFERENCES`), which P3.1 and P3.2's targeted runs had missed. Adapted: `q` keeps its word `leave`; `f` forget is offered for a pause only, since a failed, stopped or lost job is not in the current list. Checks: `test_runs.py -k "verb or offered or prompt"` 18 passed (the table walked: each state's keys, each key's command, each refused cell with its way on); no `argparse.Namespace(` in `act_on`; `-m "not slow"` 2810 passed and the 2 misses above fixed (`test_complete.py`, `test_flags.py`, `test_docs.py` 629 passed).
