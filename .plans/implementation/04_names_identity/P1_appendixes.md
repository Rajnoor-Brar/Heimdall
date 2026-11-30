# P1: a Run's folder named by its appendixes (design P7, suggestion 5)

Live doc: `docs/live/appendixes.md` (`affects: errand-file, outputs, run-flow, glossary`, `issue: I-201`). It holds the appendixes, their defaults, NAND with `suffix` winning, an optional serial, the skipped varying quantity, the recorded serial, and the decision notes:

- "a Run's folder is `<prefix tags>_<folder>_<suffix tags>`";
- "a configuration that names no serial has one Run";
- "the serial is read from the record".

## P1.1 One count tag (S)
- **Acceptance:**
  - First, read only, the log records every `@`-count tag and `events` tag written in each work dir's plot documents (`results/**/plots.toml`, `results/**/across.toml`), with `count_name` and `count_tag` of each. If any differ, the step is `blocked`: a written tag would change.
  - `plotdoc.count_tag` is deleted, and its callers call `config_model.count_name`.
- **Files:** `framework/runner/plotdoc.py`, its callers (`grep -rn count_tag framework`); their tests.
- **Check:** `python -m pytest -q $(grep -rln "count_tag\|count_name" tests/runner)`.
- **Seam:** the across document's `@events` axis over members of 1.5M, 10M and 2500 events.
- **Blocked by:** none.
- **Log:**
- 2026-11-30: read, before any change: the plot documents of both work dirs (134 in work dir 1, none in work dir 2) hold 6 distinct event counts over 122 entries (members' `events`, `@events` values); `count_name` and `count_tag` give each the same tag. Not blocked.
- 2026-11-30: **done**: `plotdoc.count_tag` deleted; `@events` and `report_sources` call `config_model.count_name`. A count past three significant digits now tags as a folder does (1234 → 1.23k; test_snapshot's expectation moved with it). Seam: `test_across.py`'s @events over 1.5M, 10M and 2500.

## P1.2 The serial recorded (M)
- **Acceptance:**
  - `record.points_manifest` writes the configuration's serial under its run section, when it has one. The `run-started` event carries `serial`.
  - The five parsers (00_Plan, Found while planning) read the field: `runs_recorder._record_serial` from the event; `plotdoc.run_label` takes `serial` as an argument, from the member's record; `session_plan`'s head from `configuration.serial`. A missing field falls back to the folder's leading digits, so old records read as before.
  - `serials_taken` and `older_serials` are P1.4's.
- **Files:** `framework/runner/record.py`, `runs_recorder.py`, `plotdoc.py`, `plot_data.py` (where a member's record is read), `session_plan.py`, the event's writer (`grep -rn '"run-started"' framework/runner`); their tests.
- **Check:** `python -m pytest -q tests/runner/test_record*.py tests/runner/test_runs*.py $(grep -rln "run_label" tests/runner)`.
- **Seam:** a points.json written by `record.points_manifest` and read back; an old points.json from `tests/fixtures/` without the field.
- **Blocked by:** none.
- **Log:**
- 2026-11-30: **done**: points.json (beside `run`) and the `run started` event carry `serial` when the configuration has one. `runs_recorder._record_serial` reads the event's, else the record folder's digits (an older event); `plotdoc.run_label(folder, mark, serial)` takes the Run document's `[source].serial` (already written by `known`), else the folder's digits; `session_plan.run_title` reads `configuration.serial`. Tests: test_runs (an event with and without), test_attempts (the manifest), test_across (`run_label` given a serial). No points.json reader parses a serial, so no old-manifest fallback is needed there.

## P1.3 Appendixes read, and the folder built (L)
- **Acceptance:**
  - The schema has `prefix` and `suffix` in `[errand]` (inherited) and `[cfg]`: lists of quantity names, `serial` and `events`. Their docs use the word "appendixes".
  - `config_model` resolves each configuration's pair:
    - the defaults (00_Plan, the gate);
    - a name in both goes in `suffix`, and `--plan` says so only when the configuration's own table names it in both;
    - a quantity the configuration varies is dropped, and `--plan` says "<q> varies here: left out of the folder's name";
    - a name that is not a quantity, `serial` or `events` is refused with `did_you_mean`;
    - a quantity with no tag here is refused (assumption 2).
  - An `events` list's configuration keeps `folder` bare (assumption 1). Its key stays `<name>_<count>`.
  - `tools_point.name_of(configuration, serial)` builds the name; `location` and `run_dir` use it.
  - `config._shared_folders` compares built names, a serial taken as its pattern. So `suffix = ["pdf"]` in two configurations fixing other pdfs is no clash.
  - Test: for every configuration of every fixture errand, the default appendixes give the folder of today's `run_dir`, compared with the name taken at `aa09b36` and written into the test as a literal list.
- **Files:** `framework/schema/run.toml`, `framework/runner/config_model.py`, `config.py`, `tools_point.py`; `tests/runner/test_paths*.py` or a new `tests/runner/test_appendixes.py`; the generated `reference/`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_appendixes.py tests/runner/test_config.py tests/runner/test_docs.py $(ls tests/runner/test_paths*.py)`.
- **Seam:** `config.load` of fixture errands, then `tools_point.run_dir`.
- **Blocked by:** P1.1.
- **Log:**
- 2026-11-30: **done**: `[errand]`/`[cfgs]` `prefix` and `suffix` in the schema; `config_chain._appendixes` resolves them (defaults, NAND to the suffix, a swept one left out and said, refusals); `config_model.name_of`/`label_of`/`name_pattern` build the name (in `config_model`, not `tools_point`: `config_imports`, rank 1, needs it; `tools_point` imports it). `run_dir` uses it; `location` is gone. An events list's `folder` is bare. `config_imports._folder_list`/`_clash` compare built names, an `NN` tag at any place a serial. Readers of the folder as a label (the run registry, `[source].label`, the serial's lines and offer, a compare figure's curves) use `label_of`; the plot and stats stages read a document's `[source].label`, so they follow. `--plan` prints `appendix_notes`. The literal list was taken at 19b63c5 (the code before this step), not aa09b36: 46 configurations of 11 fixture errands, the same before and after; an events list (1k, 2.5M; no serial and serial 3) gives the same names before and after too. Two expectations moved: `test_errand_file`'s events list (its `folder` is `pdf`, its label `pdf_2.5k`). Runner fast tests: 3044 passed.

## P1.4 Auto-serial and clean by the pattern (M)
- **Acceptance:**
  - `tools_point.name_pattern(configuration)` is assumption 4's regex. `serials_taken` and `house_clean.older_serials` use it.
  - `prefix = [], suffix = ["serial", "pdf"]` plans `<folder>_01_<pdf tag>`. A second run of the same baseline plans the same folder, and a changed baseline plans `_02_`.
- **Files:** `framework/runner/tools_point.py`, `house_clean.py`, `serials.py` if it builds a name; `tests/runner/test_serials*.py`, `test_house*.py`.
- **Check:** `python -m pytest -q $(ls tests/runner/test_serials*.py tests/runner/test_house*.py)`.
- **Seam:** `serials` choosing over Run folders made on disk under the scratch root, as a run makes them.
- **Blocked by:** P1.3.
- **Log:**
- 2026-11-30: **done**: `serials_taken` took `name_pattern` in P1.3; `house_clean.older_serials` takes it now (its own `\d{2,}_<folder>` regex gone). Tests: test_serials (`prefix = [], suffix = ["serial", "pdf"]`: `single_01_MSTW08lo`, again 01 for the same baseline, 02 for another), test_house (an older serial found by the pattern; another pdf's folder is not one). Check: 46 passed. **Found:** `house_status` shows a registry entry's configurations as `NN_<key>` (house_status.py:318): the key, not the folder, so with the serial elsewhere or other appendixes it is not the folder's name. The registry records no folder name (the recorder holds labels but writes only serials): out of P1.4's files, for the round's review.

## P1.5 A configuration with no serial (S)
- **Acceptance:**
  - `prefix = []` with no `serial` in `suffix` writes `<folder>`, with `serial_auto = False` (assumption 5).
  - A second run with another baseline is refused with the set serial's message, its hint naming `prefix = ["serial"]`. With `--overwrite`, it replaces the points. `--rerun` reruns them.
  - `plotdoc.run_label` names it by its folder, as today for a folder with no digits.
- **Files:** `framework/runner/config_model.py`, `serials.py`, `session_plan.py` (the refusal); `tests/runner/test_serials*.py`.
- **Check:** `python -m pytest -q $(ls tests/runner/test_serials*.py) tests/runner/test_appendixes.py`.
- **Seam:** `session_plan.build_plans` over a Run folder that holds a points.json of another baseline.
- **Blocked by:** P1.4.
- **Log:**
- 2026-11-30: **done**: `Configuration.numbered` (a serial in either appendix); `serial_auto` is `serial is None and numbered`. `session_plan.refuse_overwrites` lets `--overwrite` through for a configuration with one Run, and its hint (`_fresh`) names `prefix = ["serial"]` there, `serial = N+1` for a set serial; `--plan`'s warning says the same, short. `serials.approve` refuses `--new-serial` for one Run, and refuses `--overwrite` only for a set serial in the name. `run_label("single")` is `single`, as for a folder with no digits. Test: test_serials (`prefix = []`: `single`, not auto; a changed baseline refused there with the hint; `--overwrite` and `--rerun` pass; `--new-serial` refused). The `--plan` warning kept its short form, so test_errand_file's expectation stands. Check: 51 passed. Not run: a real second run with `--overwrite` (the refusal is the seam; execution is the slow suite's).

## P1.6 The glossary, and the live doc (XS)
- **Acceptance:**
  - `docs/live/appendixes.md` is complete. Its "Stable pages need" names `errand-file.md`'s serial section, `outputs.md`'s folder layout, `run-flow.md`'s auto-serial, and the glossary's new entry "appendixes".
  - The glossary itself is a stable page, so its entry is the close's.
- **Files:** `docs/live/appendixes.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P1.5.
- **Log:**
- 2026-11-30: **done**: `docs/live/appendixes.md` complete: what holds (P1.1–P1.5), V457–V459, and the four stable pages it needs (errand-file's serial section, outputs' folder layout, run-flow's auto-serial, the glossary's "appendixes", the close's). Check: test_docs 627 passed.
