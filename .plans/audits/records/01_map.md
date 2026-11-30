# The map: what is kept, what is passed, and how

Read from the code at `5867e92`. Each row names the module that writes the thing; "readers" names who acts on it. Paths are relative to a work dir unless they start with `<Himinbjorg>`.

## 1. Long-term records in a work dir: `records/<A>/<E>/<R>/`

| Record | Holds | Writer | Readers | Encoding · version | Written how |
|---|---|---|---|---|---|
| `points.json` | Every point's values, page, products, results and output folders, identity, seed, state and cause; the run's `constants`; `run`, `project`, `configuration`, `serial`, `config_file` | `configure.py:131` at acceptance; `stages.py:289` at the end | `results.load`, `plot_data` (each point's YODA), `house_status`, post tools, overlay | JSON, `indent=1` · `format` 2 (`record.FORMAT`) | `record.write_atomic` |
| `points/<p>/provenance.json` | A complete point: values, identity, seed, each tool's binary with its sha256, argv, card and result; host, git states, stack, image, times | `execute.py:582` | `reproduce`, `house_status`, `library` (seed) | JSON · `format` 2 | `write_atomic` |
| `points/<p>/identity.json` | The hashed parts of the identity | `record.write_identity` | `record.why`, `diffcmd`, `library adopt` | JSON, sorted keys · `format` 2, outside the hash | `write_atomic` |
| `points/<p>/.complete` | The identity, or the library key | `execute.py:584`, last | `record.recorded_identity`, `plot_data.marker` | text, one line | `write_atomic` |
| `points/<p>/attempts.jsonl` | A line for each attempt: verdict, cause, the tool blamed, each tool's exit, stall and warnings | `record.append_attempt`, under the point's lock | `record.state_of`, `cause_text`, status | JSONL · `v` 1, never read | `open("a")`, one line a call, under the point's lock |
| `logs/<p>/.lock` | `{host, pid, since}` of the holder | `record.PointLock` | `record.holder` | JSON in an flocked file | `ftruncate` + `write` |
| `mark` | The mark and labels | `record_snapshot.write_labels` | the plot document's `[source]`, the listings | TOML · `format` is `record.FORMAT`, 2 (`record_snapshot.py:274`); its docstring (`:222`) and `provenance.md` say 1 | `write_atomic` |
| `config/` | The errand file and its imports; `snapshot.toml`; each point's `point.toml` and final cards | `record_snapshot.write_snapshot` | `heimdall run <record>`, `diffcmd`, `--why` | TOML and the tools' own cards | staged folder, then renamed |
| `logs/<p>/cards/<tag>.json` | The card sidecar: where each value came from, and the `inert` mark | `tools_argv.py:420` (`plan.writes`) | `--plan --card`, `heimdall check` | JSON | in a point's writes |
| `run.jsonl`, `log/<t>.jsonl` | The run's own account: every event but `line`, progress once a minute; compacted when every point is clean | `events.RunLog` | `heimdall log`, `watch --file`, `house_status` | JSONL · each event's `v` 1 | `open("a")` + flush; a compaction is renamed |
| `status.jsonl` (`--journal`) | Every event, appended run after run | `events.Journal` | `watch --file`, tests | JSONL | `open("a")` + flush |
| `logs/<p>/<tag>.log` | A tool's digest: its first 100 lines, its last 200, and the lines its rules matched; `<tag>.full.log` with `--logs` | `status.Reader.write_digest` | `heimdall log`, the failure's message | text | `write_text` |
| `logs/<p>/prelim.log`, `<tag>.prepare.log`, `<tag>.diagnose.log` | Each a digest of its stage | `execute_prelim`, `execute` | `heimdall log` | text | `write_text` |
| `cluster/<stamp>/jobs.toml`, `points.txt`, `*.sbatch` | A Slurm submission's job ids, its points, its scripts | `cluster.submit` | `cluster status`, `cancel` | TOML, text | `write_atomic` |
| `records/<A>/library/points.jsonl` | The library index: `created`, `used`, `rerun`, `pruned` lines, folded on read | `library.note`, `append`, under an flock | `library.entries`, `list`, `verify` | JSONL, sorted keys · `v` 1, never read | `O_APPEND` under an flock |

**In `results/<A>/<E>/<R>/`:** `plot.toml` (the plot document: `format` in `[source]`, written by `plotdoc` through a renamed partial), `report.toml`, `statistics/<set>/statistics.csv` with its sidecar and its `inputs.sha256` stamp (`stats.table.FORMAT`, its own counter), and each page's `<page>.toml.stats.json` and `.ranges.json`.

### One point, five accounts

A point's outcome is told in five places. Each has one owner and one question it answers, so this is by design (R16, closed):

| Place | Answers | Kept |
|---|---|---|
| `.complete` + `identity.json` | Is it done, and for which inputs? | the last success |
| `provenance.json` | How was the last success made? | the last success |
| `attempts.jsonl` | What happened each time it was tried? | every attempt |
| `run.jsonl` | What did this run do, in order? | the last `log.runs` runs |
| `points.json` `state`, `cause` | What is its state now, for a reader that should not need to know the layout? | derived; rewritten each run |

## 2. Machine state: `<Himinbjorg>/runs/` (`$HEIMDALL_RUNS`)

| Record | Holds | Writer | Readers | Encoding · version | Written how |
|---|---|---|---|---|---|
| `<id>.json` | A run's entry: who, where, when, how it ended, its progress, stage and step, records, queue keys, pause and resume | `runs.begin`, `take_over`, `update`, `finish`; `runs_recorder.Recorder` at most every 2 s | `heimdall runs`, `watch`, `stop`, the queue, `status` | JSON, `indent=1` · `v` 2; a newer entry is listed and never acted on | `runs._write`: a temporary file, then a rename |
| `<id>.log` | A detached worker's stdout and stderr | the worker's process | `heimdall runs -i`, `log` | text | reserved with `O_EXCL`, then appended |
| `<id>.control.json` | `--jobs M`: `{parallelism, by, at}` | `runs.write_control`, then SIGUSR2 | the worker's control thread | JSON | `runs._write` |
| `<id>.queue.json` | One pending ask: dispatch, cancel, hold, behind | `jobqueue.ask`, under `.queue.lock` | the waiting worker, every 5 s (`QUEUE_POLL`); deleted when applied (`used_up`) | JSON | `runs._write` |
| `.queue.lock` | nothing: an flock | `runs.queue_lock` | | | |
| `<Himinbjorg>/workdirs.toml` | The work dirs a machine knows | `workdirs.save` | `heimdall work`, the shell rc, the knowledge site | TOML, hand-written | a fixed `.tmp`, then a rename (R6) |

## 3. Live channels: while a run lives, nothing reaches disk but the run log

| Channel | From → to | Carries | Encoding | Notes |
|---|---|---|---|---|
| The status fd (`$HEIMDALL_STATUS_FD`) | a standard tool → its point's reader thread | `phase`, `progress`, `xsec`, `log`, `summary`, `heartbeat` | JSON lines (`src/Status.hh`, `Kit::Json::quote`) | Non-blocking, so a slow reader never slows a generator. A line that does not fit is counted in `dropped()`, which nobody reads (R8). |
| A tool's stdout and stderr | tool → reader thread | its own text | bytes, cleaned (`status.clean`), matched by `filters.toml` | Kept as a digest, not as a whole. |
| `$HEIMDALL_CONTEXT` | runner → a script tool | a point's context (`context.toml`) | TOML | |
| The bus (`events.Bus`) | executor, stages, CLI → the view, the Hub, `RunLog`, `Journal`, `Recorder`, `Tally` | events: dicts `{v, point, tool, t, k, …}` | in memory | Subscribers are called on the emitting thread, under one lock. Kinds are listed in a docstring only (`events.py:1-20`). |
| The watch socket (`Hub`) | worker → `heimdall watch`, the client | a greeting, a backlog (`snapshot`), then live events | JSON lines over `@heimdall-watch-<pid>` | Peer is checked with SO_PEERCRED; a client 10,000 events behind is dropped and told. |
| Signals | client, `watch`, `stop`, `runs` → worker | SIGINT/TERM/HUP stop; SIGUSR1 pause; SIGUSR2 "read the control file" | | The handlers only set flags. |
| Environment | CLI → its relaunched worker; a run → Slurm jobs | `HEIMDALL_RUN_ID`, `_RESUMES`, `_CHAIN`, `_CLUSTER_JOB`, the root variables | strings | |
| Paint | runner → `Paint` | page documents (TOML), batches on argv | TOML; Paint's stdout per page | |

## 4. In-memory objects

| Object | What it is | Typed? |
|---|---|---|
| `PointPlan`, `RunFolders`, `Configuration`, `Errand` | the plan | dataclasses |
| `runs.RunEntry`, `Queue`, `RunState` | the registry read as a value; unknown keys kept in `extra` | frozen dataclasses: parsed once, `as_dict` round-trips |
| events | dicts with a string `k` | no: each kind's fields are known by its emitters and readers alone |
| `Recorder`, `Tally` | the bus folded into an entry and a verdict | dicts and sets inside |
| `watch_reducer` state | the bus folded into a view | dataclasses |
| `results.Point`, `plot_data.Member` | `points.json` read as values | dataclasses |

## 5. What every writer shares, and what it doesn't

- **Formats:** JSON for records a program reads; JSONL for anything appended; TOML for what a person edits or reads (config, `mark`, `jobs.toml`, plot documents, `workdirs.toml`); CSV for statistics; text for logs. This split is consistent.
- **Versions:** see R11.
- **Paths:** see R12.
- **Times:** see R15.
- **Atomic writes:** see R13.
- **Locks:** flock everywhere it locks (`.lock` of a point or library entry, `.queue.lock`, `.drawing.lock`, the library index), so a lock is released when its process dies, however it dies. This is consistent and right on one host.
