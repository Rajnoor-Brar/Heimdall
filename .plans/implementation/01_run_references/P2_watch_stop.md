# Phase 2 · `watch` and `stop`

Verified when: `heimdall watch 2` follows `[2]`, `heimdall stop pid:N` does what `heimdall stop --pid N` does, and TAB offers the forms.

### Step 2.1 · `-i` and the positional take a reference (S)
- **Acceptance:**
  - `watch -i` and `stop -i` drop `type=int` (`cli.py:266, 342`). `running_at` takes a reference (R3). `act_on` passes `str(number)` (`cli.py:2443, 2447`).
  - The positional is a reference by R7: `watch 2`, `watch pid:4242`, `stop id:e17e` work; `watch Demo/jets` is a config as today; `watch 2 cfg` is refused.
  - `stop pid:N` and `stop --pid N` reach the same `house.live_runs` call.
- **Files:** `framework/runner/cli.py` (`cmd_watch` `:2619`, `cmd_stop` `:1334`, `running_at` `:2204`, `act_on` `:2409`, the parser `:265-266, :341-342`); `tests/runner/test_runs.py`, `tests/runner/test_queue.py` (`:231-233`).
- **Test seam:** `cmd_watch` and `cmd_stop` with `house.live_runs` returning a real hello for this process's pid, as `test_queue.py:231` does, and the follow stubbed at `watch.follow` with its real signature (`watch.py:602`). `tests/integration/test_detached_runs.py` runs a real detached run: add one assertion there that `heimdall watch 1` follows it. Say in the log that the runner tests fake the socket and the integration test does not.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py tests/runner/test_queue.py`, then alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py`
- **Blocked by:** 1.2.

### Step 2.2 · Completion offers the forms (XS)
- **Acceptance:**
  - `("watch", "index")`, `("stop", "index")` and `("runs", "resume")` leave `FREE` (`complete.py:66-67`) and complete as `run` (`:52`).
  - `run` offers the live numbers and `id:`; after `pid:` it offers the live workers' pids (the `pid` completer, `:404`, behind the prefix).
- **Files:** `framework/runner/complete.py`; `tests/runner/test_complete.py`.
- **Test seam:** `tests/runner/test_complete.py`'s driver, with a scratch registry.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_complete.py`
- **Blocked by:** 2.1.

## Log
