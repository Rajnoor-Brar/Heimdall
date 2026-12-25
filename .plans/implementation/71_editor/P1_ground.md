# P1 · The ground

Nothing here needs an editor: each step makes `heimdall` itself better, or is a function P2 calls.

### P1.1 The binding in `heimdall.toml` · M
As [01](../../design_plans/35_editor/01_Service.md) § Which Heimdall answers.
- **Read:** `paths.WORK_TABLES` gets `machines`. `paths.binding(root) -> Binding | None`: the table of this host, by its name up to the first dot: `heimdall`, `himinbjorg`, `toolkit`, `~` expanded. `work_meta` refuses another key, a value that is not text, and a table without `heimdall`. `himinbjorg` left out is `~/Himinbjorg`.
- **Written** by `heimdall recognise --bind [PATH]`, from a loaded shell: this checkout, `$HIMINBJORG`, `$HEIMDALL_STACK`. It replaces the lines of this machine's table or adds one at the end; every other byte stays. It says what it wrote. Home is written as `~`. The code is `core/cli/bind.py`.
- **Said:** where `expects_warning` is asked, one more line when the loaded checkout, Himinbjorg or toolkit is not the table's: `heimdall: this study names <path>, and <path> is loaded`. What is loaded wins. No table: no line.
- **Docs:** rows in `cli/docs.py`; the template's comment; `INVENTORY.toml` gets `--bind` under `new`. `docs/live/editor.md` is made here (`affects:` the pages on work dirs), with this part.
- **Acceptance:** two machines' tables in one file, each read on its own host; `--bind` twice gives one table; a comment beside the old table stays; the fixture `heimdall.toml` is untouched and says nothing.
- **Seam:** `paths.binding`, `commands.cmd_recognise`. **Check:** `python -m pytest -q tests/core/primitives/test_paths.py tests/core/cli/test_house.py tests/core/cli/test_inventory.py tests/core/cli/test_complete.py tests/test_docs.py`
- **Log:**

### P1.2 One loading line · XS
- `core/offices/loading.py`: `lines(heimdall, himinbjorg, toolkit, work) -> list[str]`: `export HIMINBJORG=…`, `source <checkout>/gjallarhorn.sh` or `<himinbjorg>/stacks/<toolkit>/gjallarhorn.sh`, `export HEIMDALL_WORK=…`, `cd …`, each quoted. `slurm.script` takes its own from it; its image branch stays its own.
- **Acceptance:** every job script the tests hold is byte for byte as before; a path with a space survives `bash -n` and a run of `printf` in its place.
- **Seam:** `slurm.script`, `loading.lines`. **Check:** `python -m pytest -q tests/core/execution/test_slurm.py tests/core/execution/test_slurm_scripts.py tests/core/execution/test_slurm_image.py tests/core/offices`
- **Log:**

### P1.3 Errors and notices that say more · S
In `core/primitives/errors.py`:
- **`HeimdallError(…, key=None)`:** the misspelt word itself. Set by the raises that name one: `schema.py:126`, `:129`, `:348`, `:415`; `config_model.unknown_table`; `config.py:405`, `:621`; `derived.py:46`; `tools.py:46`; `tools_folders.py:70`, `:91`; `plotdoc.py:181`, `:323`; `paths.py:147`, `:150`.
- **`did_you_mean` returns `Near(str)`** with `choices`, best first. The text is as today. `Near.__new__(text, choices=())` keeps its default: `check` pickles errors between processes, and a `str` subclass is made again from its text alone.
- **`say_once(key, line, where=None)`** prints `line; at <where>` when given; the unused quantity's notice passes it, and its printed words stay. `errors.heard()` is a context manager that collects `(line, where)` and prints nothing.
- **Acceptance:** `render()` of every refusal as before; an error with a `Near` hint pickled and back keeps its text, `where`, `hint` and `key`.
- **Seam:** the module's own functions. **Check:** `python -m pytest -q tests/core/errand tests/core/cli/test_cli_errors.py tests/core/cli/test_check.py`
- **Log:**

### P1.4 A refusal names the file that wrote the key (I-191) · M
- **`core/primitives/where.py`:** `split(where) -> Place(file, path, lines, rest)` for the forms 01 § Diagnostics lists, `F: [plot].titles` among them. `path` is a tuple of names and indices; a quoted name with a dot stays one.
- **`Errand.writers`,** a new field, last: each key path's file, or `the command line (-D …)`. It is in no baseline or snapshot (nothing copies `Errand`'s fields).
- **`core/errand/homes.py`:** `homed(error, writers)`: the longest part of the error's path that `writers` knows gives the file, put in place of the one named; no file named (`[tools.py]`) gets it too. `_load` and `planning.build_plans` pass what they catch through it, once.
- `plot_checks.check_figures` says where a wrong `draw` stands, `[cfgs.<c>].draw` or `[errand].draw`, in place of `<file>: draw`.
- **Acceptance:** the thirteen wrong references of `i191.py` (chain, points, needs, extends, plot_points, fixed, a fixed tag, `to`, `uses`, an option, a title, gravity, a type), kept as a test with an import of its own in scratch: each names the imported file. The same mistake in the errand itself names the errand; by `-D`, the command line.
- **Seam:** `config.load`, `planning.build_plans`. **Check:** `python -m pytest -q tests/core/errand tests/core/cli/test_check.py tests/core/cli/test_plan.py tests/golden`
- **No new fixture errand.** `test_identity_golden` plans every errand of `tests/fixtures/work`, and its file is never written again; so the importing errand is the test's own, though the issue asks for a fixture.
- **Log:**

### P1.5 Every schema mistake at once · S
- `schema.walk(…, found=None)`, and `check`. Given a list, each key's refusal is added to it and the next key goes on; an unknown table is added and not entered. `colormaps.check` is called inside a key's check, so it needs nothing.
- `config.mistakes(name, text=None) -> list[HeimdallError]`: the walk's, homed; when an import, a variable or a retired name stops the load before the walk, that error and then the document's own tables walked alone.
- **Acceptance:** an errand with five mistakes in four tables gives five, in the file's order, the first the one `config.load` raises; without `found` everything as before.
- **Seam:** `config.mistakes`. **Check:** `python -m pytest -q tests/core/errand`
- **Log:**

### P1.6 `tools.check_tables(errand)` · S
- For each tool some configuration runs or names in `generate_cards` (what `configs.unused_tools` counts as used, moved to a function both call): `folder_of`, `_check_options`, and a card given to a folder without one. `card` and `filters` of the wrong type are the schema's already.
- `plan_point` keeps calling the same functions a tool, so what a plan refuses does not change.
- **Acceptance:** each refusal is the one `heimdall check` gives for that errand; an unused table gives none.
- **Seam:** `tools.check_tables`. **Check:** `python -m pytest -q tests/core/tools/test_plugin_folder.py tests/core/tools/test_tool_path.py tests/core/cli/test_check.py`
- **Log:**

### P1.7 The overlay · S
- `core/primitives/overlay.py`: `read_text(path)`, `given(buffers)` (a context manager; the paths resolved). Read through it: `config_imports.py:49`, `config.py:98`, `quantities.py:102`, `tools_folders.py:51`, `:293`, `paths.py:137`, `configs.py:28`, `:65`, `report_sources.py:240`, `:328`, `labels.py:35`.
- `labels.py` reads its macros at their first use, not at import.
- **Acceptance:** an errand, an import, a preset, a work dir's own `tool.toml` and `heimdall.toml` are each read from a buffer; with none given, every reader reads the disk; `import core.primitives.labels` opens no file.
- **Seam:** `overlay.given`. **Check:** `python -m pytest -q tests/core/errand tests/core/primitives tests/core/tools/test_tool_path.py tests/reports`
- **Log:**

### P1.8 `positions.py` · S
- `core/editor/`, a new layer in `pyproject.toml` between `core.cli` and `core.ui`.
- `of(text) -> Positions`: each key path's range of key and value, each header's, and the statements that did not parse. Method, tried (the plan, Found): `tomllib._parser`'s own `parse_key`, `parse_value` and skips, statement by statement; arrays and inline tables walked entry by entry; `[[x]]` counted; a statement that fails is noted and the next line tried. `\r\n` counts as in the file.
- `at(line, column)`: the table and key the cursor is in, for completion, in a broken statement too.
- `tomllib._parser` is private to Python: a test holds every key and value of all tracked TOML files equal to `tomllib.loads`, so a new Python that changes it fails there and nowhere else.
- **Acceptance:** that test; 200 cuts of each fixture errand, none losing a whole line above it; `run.toml` in under 50 ms.
- **Seam:** `positions.of`. **Check:** `python -m pytest -q tests/core/editor tests/test_isolation.py`
- **Log:**

### P1.9 `places.py` · M
- `place(error, texts, files) -> Placed(file, range, exact, related)`: 01 § Diagnostics, Placing: `key` first, then `where`; the key, its table's header, the first line; the key's name when it is wrong, its value when the value is. A card's `F:N` by the reading's `files`; `F:N and G:M` on the second, linked to the first.
- **Acceptance:** the probe as a test, on the fixture errands and P1.4's importing one, keys inside arrays too: misspelt, then of wrong types. No crash, all in the right file, at least 90 % on the key itself; what is not is printed as a count a form. A card's refusal is on its line.
- One parameter an errand; the part over 60 s, if any, is `slow`.
- **Seam:** `places.place`. **Check:** `python -m pytest -q tests/core/editor`
- **Log:**

### P1.10 `heimdall check --json`, and a line to click · S
- **Text:** a `FAIL` gets one more line, `at:    <path>:<line>:<column>`, when the place is exact or a header.
- **`--json`:** `{"contract": 1, "files": [{"name", "ok", "shared_by", "configurations", "points", "warnings", "errors": [{"message", "hint", "where", "key", "file", "line", "column", "end_line", "end_column"}]}]}`; lines and columns from 1, columns in characters. Reports' recipes are in it, with `"sections"`. Nothing else on stdout; the exit code as before.
- **The words of ED-10:** the docstrings of `check` and of `run --plan`, and `heimdall plan`'s help, say that Pythia's checker may read a card, and what is kept.
- **Acceptance:** one errand of each kind (sound, shared, failing, a recipe) in both forms; the output parses.
- **Files:** `cli/{check,parse,run,commands}.py`, `INVENTORY.toml`, `tests/core/cli/test_check.py`. **Seam:** `check.cmd_check`.
- **Check:** `python -m pytest -q tests/core/cli/test_check.py tests/core/cli/test_inventory.py tests/core/cli/test_complete.py tests/test_docs.py`, then, P1 being done, the fast suite once: `python -m pytest -q -m 'not slow'`
- **Log:**
