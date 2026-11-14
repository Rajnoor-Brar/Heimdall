# Phase 1 · The resolver

Verified when: [Functional §1](../../design_plans/01_run_references/Functional.md)'s table holds for every `runs` option and for `run --queued-to`, and no substring match is left.

### Step 1.1 · `run_ref` replaces `entry_of` (S)
- **Acceptance:**
  - Every row of Functional §1's form table holds, by R2, R9, R10 and R11.
  - With three live runs, `--again 5322` is refused, and the hint names `id:5322` when one id ends in `5322`. `--forget 1114`, which only a date contains, is refused.
  - `entry_of` is gone. Its callers (`again_run`, `resume_queue`, `act_on`, `set_jobs`, `forget_run`, `dispatch_run`, `queue_run`; `grep -n entry_of framework/` is empty) call `run_ref`.
- **Files:** `framework/runner/cli.py` (`entry_of` at `:2297`; callers at `:1062, 2324, 2344, 2412, 2462, 2495, 2515`); `tests/runner/test_queue.py` (`:227` moves to `run_ref`); new tests in `tests/runner/test_runs.py`.
- **Test seam:** `cli.run_ref` with the registry under `forge/scratch/` (as `test_queue.py` sets it up) and `house.live_runs` monkeypatched to return real hello dicts. Cases: digits in range; digits past the list with one id ending in them (refused, hint `id:`); `1114` in a date only (refused); `pid:<live>`; `p:<live>`; `pid:` of a paused run (R11); `id:<tail>` with two matches (listed); `p12`, `pid12`, `pid:`, `id:`, `""` (the grammar).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py tests/runner/test_queue.py`
- **Blocked by:** 0.1.

### Step 1.2 · Every `runs` option takes the forms (S)
- **Acceptance:**
  - `--resume` drops `type=int` (`cli.py:279`); `resume_run` takes a reference and refuses one that is not paused, as today.
  - `--resume`, `--forget`, `--dispatch`, `--again`, `--resume-queue`, `-i` and `run --queued-to` each reach the same entry given `N`, `pid:<n>` and `id:<tail>`. Their `metavar` is `RUN` and their help says "a run: N, pid:N or id:<tail>".
  - `docs/live/run-references.md` is written: **Now holds** the grammar; **No longer holds** "digits past the list may be an id's tail" and substring matching; **Decisions** R1, R2, R9.
- **Files:** `framework/runner/cli.py` (parser `:72, :279-295`; `resume_run` `:2286`); `docs/live/run-references.md`; `tests/runner/test_runs.py`.
- **Test seam:** one test parametrised over the seven options and the three forms, calling `cli.main([...])` with the action stubbed at its entry (the stub records the entry it got, and has the real signature).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py tests/runner/test_docs.py`
- **Blocked by:** 1.1.

## Log
- **1.1 done.** `cli.run_ref` replaces `entry_of` at every caller (`grep -rn entry_of framework tests` is empty). Digits are `live_at` alone, its refusal's hint naming `id:<digits>` by R9; `pid:`/`p:` reads the live list and refuses a pause (R11); `id:` or text with a letter or dash is an exact id, else a tail (no substring); `p12`, `pid12`, `pid:`, `p:`, `id:`, `""` and any other text with a colon get `a run is N, pid:N or id:<tail>`. `live_at`'s refusal now says `no live run [N]` (Functional §1), and `test_live.py`'s three lines that read it moved with it. New test `test_runs.py::test_a_run_is_named_by_its_form_alone`; on the old code it fails first with `AttributeError: module 'runner.cli' has no attribute 'run_ref'`. Check: `test_runs.py test_queue.py test_live.py`, 118 passed.
- **1.2 done.** `runs --resume` takes text (`type=int` dropped) and `resume_run` resolves it by `run_ref`, refusing a run that is not paused as before. The seven options say `RUN` and "a run: N, pid:N or id:<tail>"; `docs/reference/commands.md` and `MAP.md` regenerated. `docs/live/run-references.md` written (V299–V301). Four test lines that named a run by `id[-4:]` (a hex tail, all digits one time in about seven) now write `id:` before it: `test_live.py:415`, `test_queue.py:155, 197, 207`. New test `test_every_option_that_names_a_run_takes_every_form`, 21 cases, all through the real `run_ref`; on the old code it fails at `monkeypatch.setattr(cli, "run_ref", …)` (no such attribute). Check: `test_runs.py test_docs.py`: the two baseline failures only.
