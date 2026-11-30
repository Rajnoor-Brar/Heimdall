# P1: `fill_only` and `existing_only` (design P3, suggestion 1)

Live doc: `docs/live/library-modes.md` (`affects: identity, outputs, run-flow`, `issue: I-201`). It holds the four modes, what is present, the `absent` state, and the decision notes for "absent is planned, never run" and "`existing_only` generates nothing".

## P1.1 Count, then rename `"only"` (S)
- **Acceptance:**
  - First, `grep -rlE 'library *= *"only"'` over each work dir's `configs/` and `records/*/*/*/config/` is written in the log (read only). If it finds a file, the step is `blocked` by the stop rule, since a rewrite is not in this round.
  - The schema's choices are `[true, false, "fill_only", "existing_only"]`, each described.
  - Every comparison with `"only"` (the eight places of Found while planning, and `grep -rn '"only"' framework/runner | grep -i librar`) compares with `"fill_only"`.
  - The tests' `"only"` become `"fill_only"`.
  - A test: `library = "only"` is refused with a message naming the choices.
- **Files:** `framework/schema/run.toml`, `framework/runner/config_model.py`, `configure.py`, `stages.py`, `session.py`, `session_plan.py`, `library.py`'s docstrings; `tests/runner/test_library.py`, `tests/integration/test_library_share.py`; the generated `reference/`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_library.py tests/runner/test_stages.py tests/runner/test_docs.py`.
- **Seam:** `config.load` of a fixture file with each choice.
- **Blocked by:** none.
- **Log:**
- 2026-11-30: the count found one file in work dir 1 setting `library = "only"`; blocked by the stop rule, the developer ordered the round built and that line rewritten (Implementation_Notes). Schema choices, every comparison and the tests read `"fill_only"`; `"only"` is refused naming the four. Check: `heimdall build --framework docs` 0; the targeted tests with test_library, test_stages, test_docs: 1142 passed (one session with round 03's). Commit deb94e6.
- 2026-11-30: the ordered rewrite: the file backed up to `Himinbjorg/forge/backups/cf02_library_rename/`, its line 19 now `library = "fill_only"`, its comment kept (`diff`: that one line). `heimdall check` before and after: the same FAIL, `no file 'eic/zeus_validation' to import`, the file's import naming a file that is in `eic2/` and `legacy/`, not `eic/`; older than this round, and the developer's to fix. Its text loaded in memory with that import pointed at `eic2/`: every configuration's `library` is `fill_only`, and the old word is refused.

## P1.2 `existing_only` plans present points only (M)
- **Acceptance:**
  - `library.present(plan) -> bool` follows assumption 1.
  - `PointPlan` gains `absent: str = ""`.
  - In `session_plan.build_plans`, under `existing_only`:
    - every plan keeps its library key;
    - an absent plan gets `absent = "not in the library"`, stays in `every`, and leaves `plans`;
    - the refusals of assumption 5 are raised.
  - `record.state_of` gives `"absent"` for such a plan, before its other states. `STATES` holds it, and `points_manifest` writes `"state": "absent", "cause": "not in the library"`.
  - The `--plan` line under `existing_only`: `library: 2 of 4 in the library; 2 not in it, not run`.
- **Files:** `framework/runner/library.py`, `tools_point.py`, `session_plan.py`, `record.py`; `tests/runner/test_library.py`.
- **Check:** `python -m pytest -q tests/runner/test_library.py tests/runner/test_library_key.py tests/runner/test_stages.py`.
- **Seam:** `build_plans` over a fixture whose library holds two entries, made by `library.link` and a `.complete` written as `execute` writes it, with no generator run. The plans are real `PointPlan`s.
- **Blocked by:** P1.1.
- **Log:**
- 2026-11-30: `library.present`, `ABSENT`, `existing_line`; `PointPlan.absent`; `build_plans` marks absent plans and refuses `--rerun` and a configuration with none present; `record.state_of` gives `absent` first, and the manifest writes its cause. Check: test_library, test_library_key, test_stages pass (in the 1142). Commit deb94e6.

## P1.3 Its stages (S)
- **Acceptance:**
  - Under `existing_only`, the stages walked are the configuration's less `pre`, so `session.py:343`'s rule gains this case.
  - `session_plan.refusals` raises no pre-stage refusal for it.
  - The `points` stage runs over `plans`, which links them.
  - `post.plan` is given the present plans.
  - `plot` and `stats` run as for any Run.
- **Files:** `framework/runner/session.py`, `session_plan.py`, `stages.py`, `post.py` if `post.plan` must be told.
- **Check:** `python -m pytest -q tests/runner/test_stages.py tests/runner/test_library.py`.
- **Seam:** `stages.run_stages` with a recording bus, the stages' names asserted.
- **Blocked by:** P1.2.
- **Log:**
- 2026-11-30: `pre` is dropped under `existing_only` in `session.run_one` and `session_plan.refusals`; post and combined take the present plans. Check: test_stages, test_library pass. Commit deb94e6.

## P1.4 Status and the end to end (M)
- **Acceptance:**
  - `heimdall status` counts `absent`, and a point's line says "not in the library".
  - A slow integration test, light, at most 5,000 events a point:
    - a two-point config fills the library (`fill_only`);
    - a four-point config with `existing_only` over the same physics links two and runs no generator (its log says none started);
    - it draws two curves, and its `status` says "2 complete, 2 absent".
- **Files:** `framework/runner/house_status.py`; `tests/integration/test_library_share.py`.
- **Check:** `python -m pytest -q tests/integration/test_library_share.py`.
- **Blocked by:** P1.3.
- **Log:**
- 2026-11-30: status counts `absent` and gives its cause on the point's line, and leaves the pre stage out. The slow test `test_existing_only_links_what_the_library_holds_and_runs_nothing`: a `fill_only` run of two points, then four under `existing_only` with stages `points` and `plot`; it asserts the `--plan` line, every library entry still at one attempt and no new entry (no generator ran), points.json's two complete and two absent with their cause, and status' "2 complete, 2 absent". Two curves drawn is shown by the plot stage passing, not counted. Commit deb94e6. Check: its first slow run failed in the test itself (points.json's `points` is a list of entries, read as a table); fixed, it passes (1 passed, 6.5 s), and the file's other slow tests pass (in the rerun below).

## P1.5 The live doc (XS)
- **Acceptance:** `docs/live/library-modes.md` is complete. Its "Stable pages need" names `scale.md`'s library paragraph, `outputs.md`'s points library, and `identity.md`'s library key section.
- **Files:** `docs/live/library-modes.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P1.4.
- **Log:**
- 2026-11-30: `docs/live/library-modes.md` with V449 and V450; its Stable pages need names scale, outputs and identity. Check: `heimdall build --framework docs` 0, test_docs passes. Commit deb94e6.
