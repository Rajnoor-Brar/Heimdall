# Phase 1 · The question

### Step 1.1 · `serials.approve`, the flags, `remove_points` (M) ⏸
- **Acceptance:** R1–R5. With a fake TTY stdin, `o`, `n` and `q` each do what Functional §2a's table says; only more, or only fewer, gives one list; a pipe without a flag takes a new serial and logs it; `--overwrite` and `--new-serial` answer it anywhere, refused together; `--detach` and `--queued-to` ask before they return; a sweep asks each in turn, `q` cancels it; a removed pooled point leaves its library entry and no mention in the Run (`points.json`, `config/`, the links); a removed own point leaves nothing; a worker given an answer for a Run that changed refuses. 11a's R7 line is gone.
- **Files:** `framework/runner/serials.py` (`approve`, `remove_points`), `framework/runner/library.py` (`unlink`), the module holding 12's `configure` (`cli.py` or `configure.py`), `framework/runner/cli.py` (the run parser), `docs/live/auto-serial.md`; `tests/runner/test_serials.py`, `tests/integration/test_library_share.py`, `tests/integration/test_detached_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_serials.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py`
- **Blocked by:** 0.1.
- **⏸** the prompt for A3's configuration against a scratch Run of fewer points, captured under `script -qc` (or the function's output), in this log.

## Log
- **1.1 done ⏸ (the developer's standing order: go on and keep going).** `serials.approve` (the question; `Offer`, `prompt`, `Cancelled`, `seen`, `held`), `library.unlink`, `configure.remove_points` (moved from serials: Notes), `Configuration.serial_offer/serial_answer/serial_removal`; `cli.build_plans(…, ask=)`, `--overwrite`, `--new-serial`, `--serial-seen`, `_answered` (the worker's argv), `from_configured`'s refusal; `cmd_run` and `cmd_cluster` print `not run: cancelled` and exit 0 on `q`. 11a's R7 line is gone (its test now expects `--plan`'s line). Old code: `test_serials.py`'s new tests fail first with `TypeError: build_plans() got an unexpected keyword argument 'ask'`, the changed line test with the old R7 line; `test_live.py::test_q_to_its_question…` with `AttributeError: <module 'runner.serials' …> has no attribute 'approve'`. Checks: `test_serials.py` 11 passed; `tests/runner` 2424 passed, 2 failed (the baseline two), 11 skipped; alone `test_library_share.py` 3 passed (59.5 s); alone `test_detached_runs.py` 9 passed (43.8 s). The suite first found three leaks of the change, fixed: an import cycle (`record → serials → record`), `from_configured`'s `HEIMDALL_CONFIGS` left set by a test, and two `build_plans` fakes without `ask`.
- **⏸ the prompt**, A3's configuration (the 480-point one, `forge/scratch/11a/configs/`, its name in `WHICH.txt`), planned and its `config/` written into scratch records (`forge/scratch/11b/records/`), 12 point folders removed and 4 copies renamed `<name>_oldN` added, then `cli.build_plans(…, ask=True)` with a terminal stdin answering `q` (0.2 s to the question); output in `forge/scratch/11b/prompt.txt`:
  ```
  serial: 01_pdf_ptref_qed_lepton_pthatmin has this baseline, with other points
    12 more:   PDF4LHC21_pt40_qedLoff_lpdfon_pth65, PDF4LHC21_pt40_qedLoff_lpdfon_pth70, PDF4LHC21_pt40_qedLoff_lpdfon_pth75, PDF4LHC21_pt40_qedLoff_lpdfon_pth80, … (12)
     4 fewer:  NNPDF23lo_pt32_qedLon_lpdfon_pth45_old0, NNPDF23lo_pt32_qedLon_lpdfon_pth50_old1, NNPDF23lo_pt32_qedLon_lpdfon_pth55_old2, NNPDF23lo_pt32_qedLon_lpdfon_pth60_old3 (4: 0 pooled, 4 its own; 0 complete)
  o  overwrite 01_pdf_ptref_qed_lepton_pthatmin: remove the 4, append the 12
  n  a new serial: 02_pdf_ptref_qed_lepton_pthatmin (append_last)
  q  do not run
  [o/n/q] not run: cancelled
  ```
  (The scratch Run has `config/` alone, no point run: hence 0 pooled, 0 complete.)
