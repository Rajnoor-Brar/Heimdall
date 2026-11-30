# P1 Every record names its Run's folder · S

Closes R2 and I-203. Blocked by: none.

**Acceptance:**
- `points.json` carries `folder`, the Run's folder name (`config_model.name_of(configuration, configuration.serial)`). The `run started` event carries it too (`stages.py:250`, beside `record`).
- The Recorder keeps `configuration_folders`, a map from configuration to folder name: the event's `folder`, or for an older event the last part of `record`. `RunEntry` gains the field, and `as_dict` gives it back.
- `heimdall status` shows the folder name on a run's line (`house_status.py:317-318`), falling back to `NN_<key>` for an entry without it.

**Files:** `record.py`, `stages.py`, `runs_recorder.py`, `runs.py`, `house_status.py`; `docs/live/records.md` (new) and `docs/live/appendixes.md` (a line under Now holds); tests.

**Seams:** `tests/runner/test_runs.py` for the recorder and the entry; `tests/runner/test_house.py` for the line, with a configuration of `prefix = [], suffix = ["serial"]` and an entry written without the field.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runs.py tests/runner/test_house.py tests/runner/test_appendixes.py`.
