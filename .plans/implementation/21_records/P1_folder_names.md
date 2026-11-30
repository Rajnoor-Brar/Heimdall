# P1: every record names its Run's folder (design P1; R2, I-203)

Live doc: `docs/live/records.md`, made here (00_Plan, step 4). Its first Now holds: `points.json` and the `run started` event carry `folder`; the registry keeps `configuration_folders`; `heimdall status` shows them. A line goes in `docs/live/appendixes.md`'s Now holds too: "the folder's name is recorded (`folder`)".

## P1.1 `folder` in `points.json` and the `run started` event (S)
- **Acceptance:**
  - `record.points_manifest` writes `"folder": plans[0].folders.record.name` beside `run`.
  - `stages.started` adds `"folder"`, the last part of the `record` it already builds (`stages.py:250`).
- **Files:** `framework/runner/record.py`, `stages.py`; `docs/live/records.md` (new), `docs/live/appendixes.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_attempts.py tests/runner/test_appendixes.py`
- **Seam:**
  - a manifest from `record.points_manifest` for a configuration of `prefix = [], suffix = ["serial"]`, read back: `folder` is `<folder>_01`;
  - `stages.started`'s dict.
- **Blocked by:** none.
- **Log:**

## P1.2 The registry keeps each configuration's folder, and status shows it (S)
- **Acceptance:**
  - `runs.RunEntry` gains `configuration_folders: dict | None`, and `as_dict` gives it back.
  - The entry gets the map in three places:
    - `configure.entry_fields` writes `{key: Path(chosen[key].run).name}` for each accepted key;
    - `cluster.entry_fields` writes it from its record path;
    - `runs_recorder.Recorder._record_serial` sets it from the event's `folder`, else the last part of `record` (an older event), and `progress()` writes it.
  - `house_status` (`:317-318`) shows `configuration_folders[key]` where it has one, else `NN_<key>` as today, else the key.
- **Files:** `framework/runner/runs.py`, `configure.py`, `cluster.py`, `runs_recorder.py`, `house_status.py`; `docs/live/records.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runs.py tests/runner/test_house.py tests/runner/test_cluster.py`
- **Seam:**
  - `test_runs.py`: a Recorder fed a `run started` event with `folder`, and one with `record` alone;
  - `test_house.py`: a line for an entry with `configuration_folders` (a suffix serial: `pdf_01`), and one written without it, which reads `03_pdf` as today.
- **Blocked by:** P1.1.
- **Log:**
