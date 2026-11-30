# P1: a run as a chain of attempts (design P1, suggestion 8)

Live doc: `docs/live/run-chains.md` (`affects: runs-listing, live-runs`, `issue: I-201`). It holds what a chain is, its id, the `attempts:` line, how old entries are read, and the decision note "a run's id is its first attempt's".

## P1.1 Chain fields and their hand-over (M)
- **Acceptance:**
  - `RunEntry` gains `chain: str | None` and `attempt: int | None`.
  - `runs.chain_of(entries, entry) -> list[RunEntry]` gives a chain's attempts in order:
    - every entry whose `chain` is the entry's chain, ordered by `attempt`;
    - for an entry with no `chain`: the `resumed_by` links walked both ways, by `started`.
  - `runs.chain_id(entries, entry)` is the first attempt's id.
  - `runs.CHAIN_VAR = "HEIMDALL_CHAIN"`, valued `"<chain> <attempt>"`.
  - `relaunch_entry` sets `CHAIN_VAR` for a resume and for `--again`: the chain's id, and the last attempt's number + 1.
  - Every place that pops `runs.ID_VAR` (`grep -rn "ID_VAR" framework`) pops `CHAIN_VAR` beside it, and puts `chain` and `attempt` into the entry's first fields.
  - A first launch writes `chain` = its own id and `attempt` = 1.
  - `--again` keeps its refusals; only the link is new.
- **Files:** `framework/runner/runs.py`, `cli_runs.py`, `session_queue.py`, `cli_plot.py`, `configure.py`, `session.py`; `tests/runner/test_runs.py`.
- **Check:** `python -m pytest -q tests/runner/test_runs.py tests/runner/test_queue.py tests/runner/test_live.py`.
- **Seam:** `runs.chain_of` over entry dicts written by hand: a new-form chain of three, an old resumed pair, and an old `--again` with no link (a chain of one). Also `relaunch_entry` with `runs.relaunch` replaced by a function that records its `env`, of the real `CompletedProcess` type.
- **Blocked by:** none.
- **Log:**
- 2026-11-30, `a08c416`: the three new tests failed on the old code (no `chain_of`, no `given_id`, no `HEIMDALL_CHAIN` in the relaunch's env). The three pop sites of `HEIMDALL_RUN_ID` now call `runs.given_id`, which takes both variables out of the environment; `begin` writes the chain. Check: 240 passed. V447.

## P1.2 History lists, a block per run (M)
- **Acceptance:**
  - In a history list (`--N`, `--week`, `--month`) and for `-i JOB`, `house_status._listed` groups the selected entries by `chain_id`. The block shown is the latest attempt's, with one more line after its time line:

    ```
    attempts: 1 paused 11-03 18:00 · 2 stopped 11-04 02:10 · 3 done 11-04 06:12
    ```

    It holds each attempt's number, its shown state (`shown_word`, its colour) and its end (`ended_at`, `~` for a lost one). The line is left out for a chain of one.
  - A history list is ordered by the latest attempt's end. `--5` keeps five runs.
  - The current list is unchanged: it already holds only what goes or is paused.
  - `runs_rows` (`--json`) gains `chain`, `attempt` and `attempts`, a list of `{id, state, started, ended}`. `RUNS_COLUMNS` names them.
- **Files:** `framework/runner/house_status.py`, `house_render.py` if the line is painted there; `tests/runner/test_runs.py` or the listing's test file (`grep -ln "runs_listing" tests/runner`).
- **Check:** `python -m pytest -q $(grep -ln "runs_listing\|runs_rows" tests/runner)`.
- **Seam:** `runs_listing` and `runs_rows` over parsed `RunEntry` values and an empty `live` list, `now` fixed.
- **Blocked by:** P1.1.
- **Log:**
- 2026-11-30, `b087d4d`: failed first (all four attempts listed). Check: 273 passed. `-i JOB` shows the attempts line too, since it is not the current list.

## P1.3 References and pruning by chain (S)
- **Acceptance:**
  - `session_jobs.run_ref`: `id:<t>`, where `t` is a chain's id or its tail and names it alone, gives the chain's latest attempt. Any other attempt's id names that attempt. Two matches are refused as now.
  - `runs.prune` removes a chain's entries, logs, controls and asks together, only once its last attempt ended `KEEP_DAYS` ago.
- **Files:** `framework/runner/session_jobs.py`, `runs.py`; their tests.
- **Check:** `python -m pytest -q tests/runner/test_runs.py $(grep -ln "run_ref" tests/runner)`.
- **Seam:**
  - `run_ref` over a registry folder of hand-written entries under the test's `HEIMDALL_RUNS`;
  - `prune(now=…)` over a chain whose first attempt is older than `KEEP_DAYS` and whose last is not: nothing removed. Both old: all removed.
- **Blocked by:** P1.1.
- **Log:**
- 2026-11-30, `fbc04ef`: failed first (`id:<first>` named the first attempt). Check: 242 passed. Found at the round's fast suite: a 4-hex tail of digits reads as a live [N] (`run_ref`), so the test names a tail with a dash (`f9fb6c7`).

## P1.4 The live doc (XS)
- **Acceptance:** `docs/live/run-chains.md` holds P1.1–P1.3's facts and the decision note. Its "Stable pages need" names `runs-listing.md`'s "Resuming and running again" and "The current list and its block", and `live-runs.md`'s entry fields.
- **Files:** `docs/live/run-chains.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P1.3. The doc goes in each code commit as it grows; this step completes it.
- **Log:**
- 2026-11-30, `fbc04ef`: `docs/live/run-chains.md` complete; `test_docs` 603 passed.
