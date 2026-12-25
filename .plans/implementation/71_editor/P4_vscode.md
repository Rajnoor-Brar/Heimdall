# P4 · VS Code

[02](../../design_plans/35_editor/02_VSCode.md) is the specification. The extension is `editor/heimdall/`: plain JavaScript with `// @ts-check`, `extensionKind: ["workspace"]`, `engines.vscode` `^1.91.0`. It holds no rule of Heimdall's.

### P4.1 The lists of errands and Runs · M
- `core/editor/errands.py` and `run_list.py` answer `heimdall/works`, `/errands`, `/errand`, `/runs`, `/run`, as 01 § The sidebar's requests, each with `"contract": 1`.
- **Below them:** `runs.scan(records=None)` takes the `records/` to read; `ask=True` on `find.job_said`, `awaited_ended`, `not_begun`, `runs.entry`, `runs.scan` and `view.watch`. With `ask=False` nothing asks Slurm: what was said before is used, else the Run is `pending` or `waiting` with `job <N>, Slurm not asked`.
- **The words and numbers** are `runs_facts`': the part of `of` that drops another attempt's numbers and counts the points becomes a function that returns data, which `of` words and `run_list` sends.
- The errands are read in a child; the Runs in the parent, with one `find.Reader` for as long as the service lives. `heimdall/run {id, log: true}` gives `Given.log`'s lines, made in a child.
- An `id` outside the work dir's `records/` is refused.
- **Acceptance,** on synthetic records: each state's word and counts; an overseer silent past `lost_after` beside a second Run; a submitted and a handed-over Slurm Run, with a `sacct` on `PATH` that writes a file if run: it is not there after a scan; a second attempt never shows the first one's counts; `{ids}` scans nothing; the console's own list as before.
- **Seam:** `run_list`, `errands`; once over the process. **Check:** `python -m pytest -q tests/core/editor/test_lists.py tests/core/watcher tests/core/ui`
- **Log:**

### P4.2 The command line · S
- `heimdall/command {act, …}` with `act` one of `plan`, `run`, `console`, `setup`, `bind`: `{line, cwd, acts, files}`. The line is `loading.lines` and `heimdall …`, joined by ` && `, each word quoted. `acts` is true for `run`, `setup` and `bind`.
- `heimdall` in the line is the checkout's own, `framework/bin/heimdall`, by its path.
- **Acceptance:** names with a space, a quote and a `$` come through `bash` as one word each; `files` is the errand's `Reading`'s, made when there is none.
- **Seam:** the request. **Check:** `python -m pytest -q tests/core/editor/test_command.py`
- **Log:**

### P4.3 The client · M
- `binding.js`: this machine's table, as the plan's decision says, `~` expanded. `extension.js`: wakes as 02 § Starting; one client a checkout, `<heimdall>/framework/bin/heimdall __lsp` with `HIMINBJORG` set and each inherited `HEIMDALL_*` cleared; nothing starts in an untrusted window. A crash restarts it three times in three minutes. Another contract number: the message, and language help goes on.
- **`Choose`** as the plan's decision.
- **Acceptance:** `tests/editor/bindings/`, a corpus of `heimdall.toml` files, read alike by `binding.js` and `paths.binding`, or not read by the first, which says so.
- **Files:** `editor/heimdall/{package.json,extension.js,binding.js}`. **Seam:** the module, run by VS Code as Node. **Check:** `python -m pytest -q tests/editor/test_binding.py`
- **Log:**

### P4.4 The sidebar · M
- `errands_view.js`, `runs_view.js`: 02 § The sidebar, its two components, every state of the view, accessibility. Ids are paths. Icons and tones as the table there.
- **What is asked, and when:** the scan on opening, on refresh and every `scan_s`; live Runs every `live_s`, hidden or not; after a `Run…` for `follow_s`. The numbers come with `initialize`.
- Rows are made by plain functions from the answers, with no `vscode` in them (`rows.js`), so they are tested without a window.
- **Acceptance:** each row of 02's two tables, from an answer to its text, label, icon and tone; two work dirs of one name.
- **Seam:** `rows.js`. **Check:** `python -m pytest -q tests/editor/test_rows.py`
- **Log:**

### P4.5 The hand-off · S
- `terminal.js`: 02 § Handing off. Plan's terminal kept by the work dir's path, the console's its own, `Run…` a new one each, typed without Enter (`sendText(line, false)`). The prompt for unsaved files names those of `files` alone.
- **Acceptance** (in P4.7's window): `ep.cmnd` alone unsaved is named; a save that fails sends nothing; Plan sent while the console is open reaches another terminal; `Run…` ends without a newline.
- **Check:** P4.7's. **Log:**

### P4.6 Status, notices, YODA's outline · S
- `status.js`: 02 § Status, both items and the one notice. `yoda.js`: the outline of a `.yoda` file, its `BEGIN` lines by path, with no service. The settings of 02 § Settings.
- **Acceptance:** a Run seen live that ends while the sidebar is hidden gives its notice once; a service that stops gives none; the 12-block YODA fixture alone gives 12 symbols and starts no process.
- **Seam:** the deciding parts in `rows.js`; the rest in P4.7. **Check:** `python -m pytest -q tests/editor/test_rows.py`, then P4.7's.
- **Log:**

### P4.7 In the window · M
- `tests/editor/test_window.py`, marked `slow`: the installed VS Code on a scratch copy of the fixture, `--extensionDevelopmentPath`, `--extensionTestsPath` (`editor/heimdall/test/`, left out of the package), scratch `--user-data-dir` and `--extensions-dir`, `--disable-workspace-trust` but in the trust case. Skipped, saying so, with no `code` or no display.
- **It asserts** 02 § Checked by: a diagnostic's line, a completion, a tree row, the typed line, an untrusted window with no child process, two work dirs with one errand name and one `A/E/R`, P4.5's and P4.6's cases.
- If no window can be opened on this PC, the step is `blocked`, not faked, and P5.3 says which cases nobody has seen.
- **Acceptance:** all of it in under three minutes. **Check:** `python -m pytest -q -m slow tests/editor/test_window.py`
- **Log:**

### P4.8 No effect, again, and the live numbers · S
- P2.8's `strace` session with the lists, a live Run and both Slurm Runs in them.
- **Measured:** a state's change to the answer of `heimdall/runs {ids}`, over a hundred changes; a scan of 40 synthetic Runs. The figures go in the log. Over Remote-SSH it is the developer's own use (P5.3).
- **Acceptance:** no `execve`, no write; a change seen within `live_s` and 100 ms.
- **Check:** `python -m pytest -q tests/core/editor`
- **Log:**
