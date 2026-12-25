# P2 · The service

The design's [01](../../design_plans/35_editor/01_Service.md) is the specification. Tests drive a real `heimdall __lsp` over pipes, on a scratch copy of the fixture work dir with a table for this host, unless a step says otherwise. The driver is `tests/core/editor/client.py`: it sends, waits for an answer or a notice, and gives up after a limit.

### P2.1 The wire and the numbers · S
- `framework/schemas/editor.toml`: `pause_ms = 250`, `limit_s = 5`, `scan_s = 30`, `live_s = 5`, `follow_s = 600`, each with its line of doc. Read once by `core/editor/numbers.py`.
- `wire.py`: `Content-Length` framing over bytes, a message in pieces or several at once; `position(text, line, unit)` and back, UTF-16; requests answered once; the JSON-RPC errors. At the start the real stdout is kept on a descriptor of its own, and `sys.stdout` and descriptor 1 point at stderr.
- **Acceptance:** a message cut at every byte; a `μ`, an emoji and a tab in columns; a reader that prints does not reach the stream.
- **Seam:** the module. **Check:** `python -m pytest -q tests/core/editor/test_wire.py`
- **Log:**

### P2.2 The loop · M
- `commands._main` hands `["__lsp"]` over before the parser is built, as `__complete`: `server.main(Given(flags=heimdall_flags, log=log.account))`. It is in no help and in no inventory.
- One thread, `selectors` over stdin and the children's pipes, `OPENBLAS_NUM_THREADS=1` set before anything imports numpy. `initialize` answers `{"contract": 1, "version": <git revision or "">}` beside the capabilities: full text sync, completion, hover, definition, symbols, lens, quick fixes.
- **A child:** `os.fork`; it closes the stream, clears every inherited `HEIMDALL_*`, sets `HIMINBJORG`, `HEIMDALL_WORK`, `HEIMDALL_STACK`, `HEIMDALL_INSTALL`, `HEIMDALL_APPS`, `HEIMDALL_FORGE` from the binding as `gjallarhorn.sh:57` makes them, reads inside `overlay.given` and `errors.heard`, writes one JSON `Reading` and leaves by `os._exit`. Killed at `limit_s`, or by a newer edit. The parent reaps it.
- **The parent finds the work dir** by walking up from the document with `paths.is_work`, uncached. A binding that names another checkout, or none, gets no reading and one status.
- **Status** is a notice of ours, `heimdall/status {uri, state, detail}`: `checked`, `incomplete`, `late` (killed at the limit), `no binding`, `missing` (its path is not there), `changed` (Heimdall's own files are newer than the service).
- **Acceptance:** `shutdown` and `exit`, and the end of input, leave no child; a cancelled request is answered as cancelled; an edit during a reading gives the later version's findings alone; a reading that hangs (a FIFO in an errand's place) ends at the limit, and the next edit is read; a crash in a child is one line on stderr, a status, and the service goes on; two work dirs with one errand name each get their own.
- **Seam:** the process. **Check:** `python -m pytest -q tests/core/editor/test_server.py`
- **Log:**

### P2.3 A reading of an errand · M
- `reading.py`: `read(uri, version, texts) -> Reading`, as 01 § A reading lists it, plain data. `mistakes` (P1.5) first; when it has none, `config.load`, then `check_tables`, `plot_checks.validate` and, a configuration, `check_figures`; `[heimdall]`'s flags by `Given.flags`. Each error goes through `places.place`.
- **`files`:** the errand, its imports, presets of the work dir's own, templates, the cards of its tools and its card quantities, filters, a style file, the master, the files of the work dir's own tool folders it uses, `heimdall.toml`. The first part is `record_snapshot.snapshot_files`' list, split so that both call one function.
- **Files that are not there** (`heimdall files`): each card, filter, dataset, module and analysis the errand names; a warning when a build makes it (a module's program, an analysis' plugin), else an error.
- An error in an imported file is published on that file, and on the errand's `import` entry as `in <file>: …`, with the link.
- **Acceptance:** each broken errand of `test_wrong_types` and of P1.4 gives as its first finding `config.load`'s or `check`'s message; every sound fixture errand gives none. An executable not built is a warning, never an error. An errand with an import, a card, a quantity's card and a filter lists each in `files`. Two buffers open, one importing the other: the import's unsaved text is what is read.
- **Seam:** `reading.read`. **Check:** `python -m pytest -q tests/core/editor/test_reading.py`
- **Log:**

### P2.4 The other files · S
- As 01's table: a shared file (`_form` and the walk on its own tables, then each open errand that imports it), a preset (`PRESET_TABLES`), a report's recipe, `heimdall.toml`, `tool.toml`. Any other TOML: nothing, and no status.
- **Acceptance:** one sound and one broken file of each kind; a `pyproject.toml` in a work dir gets no message at all; a shared file's edit reads again the open errand that imports it.
- **Seam:** `reading.read`. **Check:** `python -m pytest -q tests/core/editor/test_reading.py`
- **Log:**

### P2.5 What is published · S
- The sources and severities of 01 § Diagnostics; the hint as the second line; `related` as a link.
- **While the TOML is half-written** nothing new is published and the status is `incomplete`. The parse error itself is published (`heimdall toml`) only when the client's `initializationOptions.toml` says no TOML plugin is active.
- **The quick fix,** `Change to '<near>'`, one a choice, from `Near.choices`, when the finding's version is the document's. It carries its edit.
- **Acceptance:** a finding kept through half-written TOML offers no fix; the fix applied and read again leaves no finding; closing a file clears what is published on it and on its imports.
- **Seam:** the process. **Check:** `python -m pytest -q tests/core/editor/test_server.py`
- **Log:**

### P2.6 Completion · M
- `toml_help.complete(text, position, reading)`: 01 § Help, the first two rows. The table by `positions.at`; keys by `schema.known_keys` and the tool folder's options in the `Reading`; names from the last good `Reading`; paths by listing the folder `paths.resolve` would look in.
- Pythia's settings in `to` come with P3.4.
- **Acceptance:** in a sound and in a half-written file: a key of `[errand]`, `[cfgs.x]`, `[tools.x]` with an option of its folder, an inline table, a `[[…]]`; a choice, a bool, a configuration in `extends`, a tag in `fixed`, a tool in `chain`, a file in `import` and `card`; a key already there is left out.
- **Seam:** `toml_help.complete`, and once over the process. **Check:** `python -m pytest -q tests/core/editor/test_toml_help.py`
- **Log:**

### P2.7 Hover, definition, symbols, lens · M
- The last four rows of 01 § Help. A hover's words are `heimdall explain`'s: its text for a key moves to a function both call (`errand/schema.py` has the entry; `cmd_explain` the wording).
- The lens is `Plan` and `Run…` with `errand_facts.read`'s count, made in a child on request; past the limit the count is `many`. It is off when `initializationOptions.codeLens` is false.
- **Acceptance:** a hover names the value in force and the file that set it, an import's and a preset's too; a definition from each kind of name; symbols of every fixture errand, a configuration's description beside it.
- **Seam:** `toml_help`, and once over the process. **Check:** `python -m pytest -q tests/core/editor/test_toml_help.py tests/core/cli/test_house.py`
- **Log:**

### P2.8 No effect, and quick · S
- **No effect:** a session of open, edit, complete, hover, define and lens over every fixture errand under `strace -f -e trace=execve,openat,unlink,rename,mkdir,connect`: no `execve` after the service's own, no file opened for writing, no socket. Without `strace` on the machine the test is skipped, saying so; it is on this PC (the design used it).
- **Time:** from the pause's end to the published answer, median under 150 ms over the fixture errands. The test prints the median and holds it to 300 ms, so that a busy machine does not fail it; the log records the figure of a quiet run.
- **Acceptance:** both. **Check:** `python -m pytest -q tests/core/editor`
- **Log:**
