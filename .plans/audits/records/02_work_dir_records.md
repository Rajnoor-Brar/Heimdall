# Records in a work dir

## R1 `points.json` stores absolute paths, and drawing trusts them · high · confirmed by reading

**What:** `record.points_manifest` writes each point's `products`, `results` and `output` as `str(path)`, absolute, along with `config_file` (`record.py:542-543`, `:551`).
- `plot_data.py:198` takes each point's YODA from `products`.
- `results.load` turns all three into `Path`s (`results.py:79-80`).
- The marker beside them is found again from the Run's folder (`plot_data.py:190`), so a member's marker and its YODA can come from two different trees.

`provenance.json` writes the same paths through `portable` (`record.py:480`, `:496`), and V461 made identities survive a moved work dir. The manifest does not survive one:
- **A copied work dir** (a `cp -r`, an rsync to the cluster or a laptop) draws the original's YODAs for as long as the original is there, without a word, and draws nothing once it is gone.
- **A moved one** draws nothing until it runs again.

**Check that closes it:** a test copies the fixture's Run (records and results) to another root and draws it. Every YODA read comes from the copy, and an old manifest with absolute paths still draws in place.

## R2 No record names a Run's folder · medium · confirmed by reading · overlaps I-203

**What:** since V457, a Run's folder is `config_model.name_of(configuration, serial)`, built from the configuration's `prefix` and `suffix` as they are now. No record stores the name it was built to:
- `points.json` has `run`, `configuration` and `serial` (`record.py:549-550`).
- The `run started` event carries `record`, the whole path (`stages.py:250`). The Recorder keeps only the path list (`records`) and the serials (`runs_recorder.py:126-140`).
- `house_status.py:317-318` prints `f"{serials[key]:02d}_{key}"`, which is the folder only when the appendixes are the defaults and `folder` equals the key (I-203).

Once a configuration's appendixes change, a record's own folder name can no longer be derived from its config. Readers that need the name already find it from the path they hold, so the line in `heimdall status` is the only visible defect.

**Check that closes it:** `points.json` and the `run started` event carry `folder`. The registry keeps `configuration_folders` (configuration → folder name). A run's line in `heimdall status` shows that name, and an older entry without it falls back to `NN_<key>`, tested with a configuration whose serial is in its suffix.

## R3 An attempt's number counts the lines that parse · low · confirmed by reading

**What:** `record.append_attempt` numbers a new attempt `len(attempts(plan)) + 1` (`record.py:246`). `attempts()` passes over any line that does not parse (`:237-239`). So after a torn line (a process killed mid-write, a disk filling up), the next attempt takes the number the torn one had. The file is then out of order, and `n` no longer counts the attempts.

**Check that closes it:** the number is the last parsed `n` + 1, or the line count. A test writes a torn line and appends.

## R4 `outputs.md` names a `tag` file · low (doc) · confirmed by reading

**What:** the layout in `docs/stable/guide/outputs.md` lists `tag   the folder's tag and labels (TOML)`. The code writes and reads `mark` (`record_snapshot.py:199`), and `provenance.md` says `mark`. The `<R>` there is `NN_<name>`, which `live-appendixes` already overlays.

This is a stable page, so it changes only through a live doc, until it is crystallised.

**Check that closes it:** a live doc that names `outputs` says `mark`, and `--drift` lists the page.
