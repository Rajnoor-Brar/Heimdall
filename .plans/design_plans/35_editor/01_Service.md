# 01 · The service

`heimdall __lsp`: a language server on stdin and stdout, hidden as `__complete` is. Package `framework/core/editor/`, a layer between `core.cli` and `core.ui` in the import contract. Standard library only.

| Module | One job |
|---|---|
| `server.py` | the loop: messages in and out, documents, children, what is cancelled |
| `wire.py` | JSON-RPC framing; `sys.stdout` pointed at stderr, so no reader's `print` breaks the stream |
| `reading.py` | what a child does: read a document and return a `Reading` |
| `positions.py` | key path → ranges of key and value, inside arrays too, in a half-written file too. It drives `tomllib`'s own parser line by line; a test holds its keys equal to `tomllib.loads`'s |
| `places.py` | a `HeimdallError` → a file, a key path, a range |
| `toml_help.py` | completion, hover, definition, symbols, lenses for TOML |
| `card_help.py`, `catalogue.py` | the same for `.cmnd`; the settings of the tool whose card it is, read by that tool's folder (`standard/tools/pythia/catalogue.py` reads `xmldoc/`), since the core names no tool |
| `errands.py`, `run_list.py` | the sidebar's requests |

Its numbers (pause, time limits, sizes) are keys of `framework/schemas/editor.toml`, never constants.

## Which Heimdall answers

A work dir says it, in its `heimdall.toml`, a table a machine:

```toml
[machines.lab]                       # the machine's short host name
heimdall   = "~/Github/Heimdall"
himinbjorg = "/opt/me/Himinbjorg"
toolkit    = ""                      # or an isolated stack's name
```

- **Reading needs these paths and nothing loaded.** The editor's own environment is ignored.
- **A command in a terminal needs the stack,** Plan and the console too. Its line exports `HIMINBJORG`, sources the checkout's `gjallarhorn.sh` or the toolkit's, and enters the work dir, as `slurm.script` does for a job. Both take the line from one function.
- **In a terminal what is loaded wins,** and `heimdall` says in one line when it is not the table's.
- **No table for this machine:** no reading. The editor says so and offers to choose; `heimdall recognise --bind` writes the table from a loaded shell.
- **One service a Heimdall checkout,** for all its work dirs, Himinbjorgs and toolkits. The client reads this one table itself, since it must know what to start.
- `paths.work_meta` refuses an unknown table, so each checkout in use needs this change before a study gets the table.
- **No `[work]` above a file:** the service serves `.cmnd` alone. A `.yoda` file needs no service ([02](02_VSCode.md) § Starting).

## Protocol

Columns are UTF-16 code units, turned in one function of `wire.py`. A change sends the whole text. `$/cancelRequest`, `shutdown`, `exit` and the end of input are handled.

## A reading

1. An edit, an open or a save marks the document. After `pause_ms = 250` without another, the parent forks a child with every open buffer of the document's work dir and the versions they had.
2. The child sets its roots from the work dir's binding (above) and clears every other `HEIMDALL_*` it inherited, reads with the overlay, sends one `Reading` through a pipe, and exits. Killed after `limit_s = 5`.
3. The parent publishes its findings if the versions are still current, and keeps it. A newer edit kills the child.

**A `Reading`** holds the findings; the names of configurations, quantities, tags and tools; each tool folder's options; each key's value and the file that wrote it (`Errand` keeps `writers` for this); the imports; every file of the work dir the errand reads (`files`: what `record_snapshot.snapshot_files` lists, its cards taken from the tools and quantities, since there is no plan here; the files of a tool folder of the work dir's own; `heimdall.toml`); the symbols. Completion, hover and definition are answered by the parent from the last good one, with no fork.

**The parent** is one thread, with `OPENBLAS_NUM_THREADS=1`, and never loads an errand, a card or a tool folder: `labels.py` reads its macros when used, not at import. Of a work dir it reads the Runs' records alone, since a silence is measured between two looks (§ The sidebar's requests). When Heimdall's own files change under it, it says `Heimdall changed: restart the service`.

**The overlay.** `core/primitives/overlay.py`: `read_text(path)` returns an open buffer's text, else the file's. Readers of errands, presets, tool folders and cards call it in place of `path.read_text`. Nothing but the service fills it, so every other command reads the disk as before. Some ten calls in `core/errand`, `tools_folders`, `paths` and `report_sources` change. A file never saved counts as absent.

**Which reading a TOML file gets**, by where it is and what it holds:

| File | Read by |
|---|---|
| `configs/**` with `[errand]` | `config.load(name, text=…)` |
| `configs/**` without it | `_form` and `schema.walk` on what it has; then each open errand that imports it (`configs.importers`) |
| a preset | as above, held to `PRESET_TABLES` |
| a report's recipe | `report_sources.load_recipe` |
| `heimdall.toml`, `tool.toml` | the reader each has |
| any other | nothing: the service stays silent |

## Diagnostics

| Source shown | Finds | Severity |
|---|---|---|
| `heimdall toml` | the file does not parse (only when no other TOML plugin says so) | error |
| `heimdall` | every schema mistake; then the first of the rules beyond the schema | error |
| `heimdall` | a tool that is no folder; an option its folder lacks; `card` and `filters` of the wrong kind: `tools.check_tables(errand)`, which planning calls too | error |
| `heimdall files` | a card, dataset, module or analysis that is named and not there | error; warning when a build makes it |
| `heimdall plots` | `plot_checks.validate` and `check_figures`, after a clean load; the two checks that need a plan stay with `heimdall check` | error |
| `heimdall` | what Heimdall only warns of, such as an unused quantity (`say_once` gets a sink) | warning |
| `heimdall card` | § Cards | error, warning, information |

- **Every schema mistake at once.** `schema.walk` and `check` take an optional `found` list; given, they add to it and go on, else they raise as today. That is 14 raises in one file, and one call of `colormaps.check`. The later rules need a sound table, so they still stop at the first. A wrong import, variable or retired name stops the load before the walk, so the document's own tables are then walked alone.
- **While the TOML is half-written** nothing new is published: the last findings stay, moved by the editor, and the status says `not checked: the TOML is incomplete`.
- **A file check never expands a sweep.** Counting points is a request of its own, under the time limit; past it, the count reads `many`.

**Placing.** A misspelt key is named only in an error's message today, so `HeimdallError` gets `key=`, set by the nine or so raises that name one. `places` takes it first, then reads `where` (`F`, `F: [a.b]`, `F: [a.b].key`, `F: [a.b].points[1].tag`, `F (preset)…`, `[a.b] …`, and a card's `F:N` and `F:N and G:M`, `G` often `F`: marked on the second place, linked to the first). A card's name there is bare, so the reading's `files` say which file it is. The file is the one `writers` names for that key, so a wrong reference in an import lands in the import (I-191). `positions` finds the range, the first of these that is there:

1. the key: its name when the key is wrong, its value when the value is;
2. the table's header;
3. the file's first line, with `where` kept in the message.

An error in an imported file is published on that file, and on the importing errand's `import` entry as `in common.toml: …`, linked. The hint is the message's second line.

**A quick fix** exists where Heimdall already guesses: `did_you_mean` returns a `Near(str)` carrying its choices, so `Change to 'baseline'` needs no reading of prose. It is offered only while its reading is of the document's present version: a finding kept through half-written TOML has none.

## Help in an errand

| Asked | Answer | From |
|---|---|---|
| completion of a key | the keys of the table the cursor is in, one line of doc each; those already there left out | `schema.known_keys`, the tool's folder options |
| completion of a value | choices, `true`/`false`; configurations (in `extends`, `needs`), quantities and tags; tool tags in `chain`; Pythia's settings in `to = { pythia = "…" }` and Rivet's options; files in `import`, `card`, `datasets`, and in the values of a quantity with `to = { "<tool>/card" = true }`; analyses | the schema, the last good `Reading`, the catalogue |
| hover | type, default, accepted values, effect; then the value in force and which file set it | `explain`, `writers` |
| go to definition | an import's file; a configuration in `needs`; a tag's `[tools.x]`; a quantity, in the file that wrote it; a card, a quantity's too | `writers`, `included` |
| symbols | tables, with a configuration's description | `positions` |
| lens over `[cfgs.x]` | `16 points · Plan · Run…` | `errand_facts.read` |

Completion works in a file that does not parse: the table comes from `positions`, the names from the last good reading.

## Cards

A `.cmnd` is read by `core.tools.cards` with the rules of `pythia/tool.toml`, so what counts as a comment has one owner.

- **The catalogue** is read once from the Pythia of the toolkit in use, `share/Pythia8/xmldoc/`. Names compare without case. Hover gives type, default, range, options and Pythia's text, and names the version. A number at the start of a line, or as the value of `Beams:idA` and its like, hovers as its particle (`ParticleData.xml`).
- **Warnings:** a setting the catalogue lacks, with a near name; a value of the wrong kind; a value outside `min`–`max` or not an option.
- **In a work dir, what the runner refuses** is an error on its line: a setting twice in one card, a line with no `=`, and what the tool's folder names in `refused` and `reads` ([cards](../../../docs/live/cards.md)): today a `/* … */` block, `Main:subrun`, a `{` left open, a user's own `include`; and `! heimdall: settings`, which is for scripts. The editor keeps no list: a pattern added to the folder shows here too. The message and the hint are the folder's.
- **All of a card's mistakes at once.** `cards.parse` and `merge` stop at the first (read 2026-12-25). They take the optional `found` list that `schema.walk` takes.
- **Information,** in a work dir: a setting the runner owns (`owned`): `the runner sets this; the value here is not used`. Hover on one in `[card.gravity]` adds where it goes: `read before the other settings (gravity -100)`.
- **Outside a work dir** a card has the catalogue's help and warnings, from the default Himinbjorg of the user's own settings.
- **The same catalogue** checks and completes the keys of `to = { pythia = … }`.
- **No catalogue:** one information line, `settings not checked: no Pythia found at …`.

Herwig, Sherpa, MadGraph and Whizard cards get no findings in this design.

## The sidebar's requests

Each answer has `"contract": 1`; `initialize` returns the same number and Heimdall's version. A client that knows another number says which side to update, and keeps the language help.

Each request names its work dir (`work`), but for `heimdall/works`.

| Request | Gives |
|---|---|
| `heimdall/works {folders}` | the work dirs in the window's folders: `[{work, name}]` |
| `heimdall/errands` | `[{name, uri, configurations, error}]` |
| `heimdall/errand {name}` | `[{key, description, points, runs_plain, range}]` |
| `heimdall/runs {limit}` or `{ids}` | `[{id, name, attempt, state, at, cause, done, failed, of, unheard, live}]`; with `ids`, those Runs alone and no scan |
| `heimdall/run {id}` | its drawn pages, log and folder, as URIs |
| `heimdall/command {act, id or errand, configuration}` | `{line, cwd, acts: bool, files}`: the shell line, quoted here, the environment's loading before it; the files it will read, from the errand's `Reading`, made now when it has none |

- **`id` is the record's absolute path,** so two work dirs with one `A/E/R` never meet (ED-12). A path outside this work dir's `records/` is refused.
- **It asks Slurm nothing.** A listing today runs `sacct` for each Slurm Run not begun and waits up to 60 s. The service's scan passes `ask=False`, and a Run whose overseer has not begun reads `pending`, or `waiting` after a hand-over, with its job and `Slurm not asked`. `ask=False` is new: today's `wait=False` still runs `sacct`, in a thread. `view.watch` takes it too.
- **State and counts are the console's:** `runs_facts.state_of`, and the totals and `unheard` of `view.watch`. The lines of `runs_facts.of` that drop another attempt's numbers become a function both call, since `of` itself answers in markup.
- **A killed overseer.** `runs.entry` calls its Run live as long as its files are there; `unheard 90 s`, past the console's `lost_after`, says otherwise. It needs one `find.Reader` kept as long as the service, and I-357 fixed: today a second Run in the list sets the first one's silence back to 0.
- **One work dir's Runs.** `runs.scan()` walks every registered work dir today; it takes the `records/` to read.
- **The client never builds a command.** It shows and sends `line`.
- **Cost:** a full scan of a real work dir's 33 Runs was measured at 0.25 s, one read by name at 2 ms (design 33). So the list is scanned on opening, on refresh and every `scan_s = 30`; live Runs are read every `live_s = 5`. While the view is hidden the list is not scanned, but the Runs already seen live are still read, for the status item and the notice. After a `Run…` is handed off the scan goes on for `follow_s = 600`, or until the new Run is seen.

## Tests

In `tests/core/editor/`, on the fixture work dir in `forge/scratch/`.

- **Placing:** today's probe kept as a test. Keys of every fixture errand, inside arrays too, misspelt, then given several wrong types: no crash, at least 90 % with the key itself marked, all in the right file. What passes silently is held to a list. A fixture errand that imports another joins them.
- **Agreement:** each broken errand gives the first message of the functions `heimdall check` calls (I-351 first); each sound one gives none. `[heimdall]`'s flags are checked in `core.cli`, which hands that function to the service.
- **No effect:** a session of open, edit, hover, complete and list under `strace`: no write outside the pipes, no `execve`. The list holds a submitted Slurm Run and a handed-over one.
- **The stream:** a real child process driven over pipes; a reader that prints; a buffer edited during a reading; a reading that hangs; two open buffers, one importing the other; two work dirs with one errand name.
- **Runs,** from synthetic records: each state's word; an overseer silent past `lost_after`, with a second Run in the list; a Run that ends while the view is hidden gives its end once; a second attempt never shows the first one's counts.
- **Files:** an errand with an import, a card, a quantity's card and a filter lists each.
- **Time:** from the pause's end to the answer, under 150 ms at the median on the fixture errands.
