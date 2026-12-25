# P0 · The defects

### P0.1 What this PC can plan · XS
- Round 70's last suite counts are copied into the log below: they are what later suites are read against.
- If `Himinbjorg/apps/` still does not exist, planning gets placeholder executables, as round 70's N1 had: files that exist and exit 97, in `~/Scratch/editor/apps`, named by `HEIMDALL_APPS`. Not in the repo, not in Himinbjorg. A card checker that exits 97 is noted as `failed to run` and the plan stands (`tools_check.py:137`), so Pythia's own reading of a card is not tried here: the report says so. Building the apps is not this round's.
- **Acceptance:** `heimdall check` on a scratch copy of the fixture work dir says `ok` for every errand that round 70 could plan.
- **Files:** none. **Blocked by:** round 70's review.
- **Log:**

### P0.2 `heimdall check` runs the plot checks (I-351) · XS
- `cli/check.py` `_plan`: `build_plans(…, split=SPLIT, checks=PlotChecks)`, as `run` and `show` do. `PlotChecks` stays in `cli/run.py`.
- A configuration whose points are only counted (`count_alone`) has a sibling that is planned, which the checks read.
- **Acceptance:** the eight mistakes the issue counts, each an errand of the test's own in scratch, are `FAIL` with exit 2 and the message `run --plan` gives. The issue names four: `draw` naming no set, a band that is no curve axis, a label citing an unknown quantity, a data map without a file. The other four are taken from `plot_checks`' own refusals: a fit's, a pad's, a `between`'s and a title's. Every fixture errand stays `ok`.
- **Files:** `framework/core/cli/check.py`, `tests/core/cli/test_check.py`. **Seam:** `check.cmd_check`.
- **Check:** `python -m pytest -q tests/core/cli/test_check.py`
- **Log:**

### P0.3 A wrong type is refused, never a crash (I-338) · S
Eight places read a table before `schema.walk` has seen it.
- **A shape check in `config_imports._form`,** so in the file and in each import: every top-level table is a table; each entry of `[tools]` and `[cfgs]` is one; `[errand] configuration` is text. The words are `schema`'s own: `[cfgs] is a table`, `'configuration' must be a string`. `_load` calls `_form` again after `-D`, which covers that too.
- **`[tool.input]` and `[tool.output]` get `items = "str"`** in `framework/schemas/run.toml`, so the walk refuses a list inside the list (`config.py:419`, `:423`). `run.schema.json` is written again from it.
- **Acceptance:** each of the eight, from the issue's probe, is a `HeimdallError` whose `where` names the key. The whole probe (every key of each fixture errand, seven wrong values) crashes nowhere. What it lets pass although the schema's type forbids it is held to a list in the test, each entry with its reason.
- **Files:** `config_imports.py`, `run.toml`, `run.schema.json`, `tests/core/errand/test_wrong_types.py` (new). **Seam:** `config.load(name, text=…)`.
- The whole probe takes about 40 s: it is marked `slow`, a parameter an errand file. The eight are fast tests.
- **Check:** `python -m pytest -q tests/core/errand/test_wrong_types.py tests/core/errand/test_errand_file.py tests/core/errand/test_schema_walk.py tests/test_docs.py`
- **Log:**

### P0.4 `heimdall log` takes a log file's path (I-353) · S
- **A file:** when the argument is an existing `.avro` under a record's `logs/`, `heimdall log` prints that file's lines, read by `core.logging.read.read_avro` and worded as `recorded.tool_lines` words them. So a point's, a shard's, one of `staff/` and one of `stages/` open alike.
- **A folder:** `targets.log_target` reads `logs/<NNN>/points/<point>` as the point, and gives the launch's number too, which `heimdall log` uses as `--attempt`. `diff`, `mark` and `show` ignore the number.
- **Acceptance:** the issue's four files; `logs/001/points/<point>` gives launch 1's lines when launch 2 is the last; `<A>/<E>/<R>/<point>/<tool>` as before.
- **Files:** `core/tools/targets.py`, `core/cli/log.py`, their callers, `tests/core/cli/test_readers_a.py`. **Seam:** `log.run(target)` on a recorded Run of the tests.
- **Check:** `python -m pytest -q tests/core/cli/test_readers_a.py tests/core/cli/test_readers_b.py tests/core/cli/test_one_cli.py`
- **Log:**

### P0.5 `watch` forgets only its own Run's files (I-357) · XS
- `find.Reader.forget(keep, under)`: drops what lies under `under` and is not in `keep`. `view.watch` passes its record. It has no other caller.
- **Acceptance:** two Runs read in turn through one `Reader`, with a clock of the test's own: after 95 s of silence the first says 95 s and is `unheard`; a foreman's file gone from a Run is still forgotten.
- **Files:** `core/watcher/{find,view}.py`, `tests/core/watcher/test_watcher.py`. **Seam:** `view.watch`.
- **Check:** `python -m pytest -q tests/core/watcher tests/core/ui/test_watch.py`
- **Log:**
