# Better alternatives, weighed

This is the review the developer asked for: for each layer, what Heimdall does, what else it could do, and which fits. What Heimdall needs:
- a work dir is files that a physicist copies, tars, rsyncs to a cluster and reads with `cat`, years later;
- one person runs it, on one machine or a Slurm cluster;
- an older checkout must still read a newer machine's registry (V182);
- volume is small, a few events per second per tool.

## Long-term records: JSON, JSONL and TOML files

| Alternative | For | Against | Verdict |
|---|---|---|---|
| **Keep the files, with one set of conventions (R11–R15)** | Readable, greppable and diffable; they move with the work dir; no daemon or library to version | Each file writer must be atomic; no query across Runs | **Recommended.** The defects are in conventions, not in the choice of files. |
| SQLite per work dir (one `records.db`) | Transactions, queries across Runs, one file | Binary; unsafe on NFS and on some cluster scratch filesystems; a corrupt database loses every Run, where a corrupt file loses one; git and rsync see a blob | Rejected for records. |
| Parquet or HDF5 for `statistics.csv` | Typed and fast | The tables are small; CSV is what the developer opens | Rejected. |

## The run registry: a JSON file for each run

| Alternative | For | Against | Verdict |
|---|---|---|---|
| **Keep a file per run, with the inbox for asks** | `cat`-able. An older checkout reads a newer entry (`extra`). One writer per entry, and the flock is released on any death. The asks already follow at-least-once delivery with idempotent appliers (03, "Not a finding"). | Read-modify-write needs care (R5), and the lock is shared between users (I-197) | **Recommended**, with R5 and I-197 fixed. |
| SQLite with WAL in `<Himinbjorg>/runs.db` | One transaction replaces the queue lock and the ask files; `heimdall runs` becomes a query | Every checkout must agree on one schema, and migrating it is a new ask-first. Himinbjorg can be on a network home directory, where SQLite's locks are not safe. The developer asked for a small JSON file a run (V182). | Rejected, unless the registry grows past a few thousand entries. It keeps 30 days. |
| A daemon (a broker, or a long-lived `heimdalld`) | Push, not poll; one owner | Something that must be running, started, upgraded and debugged on a lab PC and a cluster's login node | Rejected. |

## The event stream: dicts on an in-process bus, JSON lines on a socket and in `run.jsonl`

| Alternative | For | Against | Verdict |
|---|---|---|---|
| **A table of kinds in `events.py`, each kind's required fields, checked by a test at every emit site; one encoder (R9)** | The contract lives in code, not a docstring; cheap | Not a type the checker enforces | **Recommended.** |
| A dataclass for each kind | mypy checks every emitter and reader | About 15 kinds, dozens of emit sites, readers that take `.get` with defaults, and an older `run.jsonl` to read: a large change for a stream that works | Rejected for now. |
| msgpack or protobuf on the wire | Smaller and faster | The volume is tiny; `run.jsonl` is read by people and by `grep`; the C++ side would need a library | Rejected. |
| Python's `logging` | Standard handlers and levels | The bus already is a structured logger with typed listeners; `logging` would be a second path with weaker structure | Rejected. Heimdall uses no `logging` today, which is consistent. |

## The tool status protocol: JSON lines on a non-blocking fd

| Alternative | For | Against | Verdict |
|---|---|---|---|
| **Keep it; resync in the reader (R8)** | No rebuild of App_Pythia, so no identity moves | A line longer than PIPE_BUF can still be cut | **Recommended.** |
| Cut a message in `Status.hh` so every line fits PIPE_BUF, and send `dropped` in the last `summary` | Fixed at the source | Rebuilding App_Pythia and App_yd2rt reruns every point that used them (ask-first) | Recommended **at the next rebuild made for another reason**, as an issue, not now. |
| A shared-memory ring or a socket | No size limit | Complexity for a channel that carries a few lines a second | Rejected. |

## In-memory objects

`RunEntry` is the model: parsed once, typed, and round-tripping with unknown keys kept. `points.json` read as `results.Point` is close to it. The events are the one place a dict travels far untyped, and the kinds table answers that. Nothing else needs to change.
