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
- **2.1 done.** `watch -i` and `stop -i` take text; `running_at(ref, verb)` resolves by `run_ref`, its refusals naming `[N] <id>` (an ended run: `<id> is <state>: it cannot be <verb> from here`); `act_on` passes `str(number)`. `positional_ref` moves a positional that is digits or starts `pid:`, `p:`, `id:` to `-i`, refusing a configuration, `--file`, `--pid` or `-i` beside it, the hint naming `./<digits>`. New `test_live.py::test_watch_and_stop_take_a_run_as_their_positional` (`watch 3`, `pid:`, `p:`, `id:` follow one socket; `stop pid:N` and `stop --pid N` make the same `house.live_runs` call and signal); on the old code `watch 3` is read as a config and it fails. These runner tests fake the socket (`cli.connect`, `house.live_runs`); `tests/integration/test_detached_runs.py` does not: its watch now follows the detached run by its `[N]`, read from `heimdall runs`. `[1]` would not do: the developer's live runs on this machine are listed in the test's registry too (unrecorded sockets), and `watch 1` followed one of them read-only until the timeout. R9's hint now goes beside the live list, not instead of it: two `test_live.py` cases failed when a random hex id ended in the index. Checks: `test_runs.py test_queue.py test_live.py` 140 passed; `tests/integration/test_detached_runs.py` alone, 7 passed.
- **2.2 done.** `watch -i`, `stop -i` and `runs --resume` left `FREE` and complete as `run`. `run` and `run_going` (`run --queued-to`) now offer the forms: nothing typed gives the live numbers and `id:`, `pid:` (no space after); digits, the live numbers; `id:`, the ids behind it; `pid:` or `p:`, the live workers' pids; a bare id, the ids as before. The live numbers are `house.live_entries`', so TAB reads the sockets as `heimdall runs` does. The test monkeypatches `house.live_runs` to none, so the machine's own live runs are not numbered in it. On the old code `ask("runs", "--again", "")` gives the three ids and the test fails. Check: `test_complete.py test_imports.py`, 30 passed.
