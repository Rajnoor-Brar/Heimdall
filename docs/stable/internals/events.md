---
id: events
summary: what a tool says and how it is read (the status pipe, filters.toml), and Heimdall's logs: records, codes, criticality, intensity, packaging, reading them
code: framework/core/logging, framework/core/primitives/textlog.py, framework/schemas/logs.toml, framework/schemas/defaults/logs.toml
---

# What a tool says, and the logs

## From tool to runner

| Tool | Channel | Read by |
|---|---|---|
| `status = "standard"`: our apps, module programs, `heimdallkit` tools | JSON lines on `$HEIMDALL_STATUS_FD` | `core.logging.capture.Capture`, a pipe per process |
| `status = "filters"`: every other tool | stdout and stderr | the same, each line matched against `filters.toml` |
| any tool with a `filters.toml` | stdout and stderr too | the same rules (Pythia's error statistics beside its protocol) |
| `status = "none"` | stdout and stderr | the last line only |

- **stdout is never the status channel:** it may carry HepMC, and always carries chatter.
- **The supervisor reads both pipes** as they fill, so a tool that prints fast never waits on a full one.
- **A filter rule never fails a run.** The exit code does.
- **Clean text:** every line is cleaned before it is matched, shown or written (`textlog.clean`): escape sequences, then control characters but tabs. A line a bare carriage return rewrote is saved only at its last state.

## `filters.toml`

For a tool that only prints. Each line is matched against the rules in order, and the first match wins. A folder's rules, or a user's via `filters = "<file>"`.

```toml
[[rule]]
match = '^Event (?P<done>\d+) \('     # a Python regex
emit  = "progress"

[[rule]]
match = '^Reading events from'
emit  = "phase"
phase = "analysing"                   # a fixed name; else the (?P<phase>…) group, else the match
```

| `emit` | Needs | Makes |
|---|---|---|
| `progress` | `(?P<done>…)`; optionally `total`, `elapsed`, `xsec`, `xsec_err` | a progress message; a line with no total takes the events the tool makes or reads |
| `xsec` | `(?P<xsec>…)`, optionally `xsec_err`, in pb | a σ message |
| `phase` | `phase = "…"`, or a `phase` group | a phase message |
| `warn`, `error` | | a log message with the line |
| `ignore` | | nothing, and stops the lines below from matching |
| `reason` | optionally `level` | what a failure is put down to: the last 5 kept, and a failed tool's message quotes the last |
| `fact` | optionally `xsec`, `xsec_err` | the line, kept with the attempt (the first 20) |
| `stat` | `(?P<count>…)`, optionally `what`, `level` | a row of a counts table kept with the attempt: Pythia's error statistics |
| `integration` | `(?P<xsec>…)`, optionally `xsec_err`, `phase` | a prepare step's σ as it integrates |

Any rule may also name a `phase`. A rule matches anywhere in a line unless it anchors itself with `^`: Sherpa says what matters mid-line, so its folder lists its own errors and its warnings that say "Error" before its general rules. Lines split on `\n` and `\r`, so a counter rewritten in place is read. A rule that stops matching costs a progress bar, not a result.

**Progress is state, never a log record.** Counts, phases and rates go up in beats and are shown from the `.state` files ([views](views.md)). Until a tool's own lines name a phase, its word is its folder's `[tool] doing` ([tool-contract](tool-contract.md)).

## The logs

Every member of the staff and every tool's try writes one file, a **logstream**: Avro, one writer, a record a line said. A record (`schemas/logs/record.avsc`) has its time, its criticality, a **code**, who wrote it, the task and fence, and the code's arguments. The sentence is not stored: `schemas/logs.toml` gives each code its criticality and its words, so a log is counted and filtered by code, and worded when it is read. A renamed code keeps its old name under `[aliases]`.

| Criticality | Says |
|---|---|
| 0 Info | what went as planned |
| 1 Notice | a choice Heimdall made: a shard spared, a foreman retired |
| 2 Warning | something odd that costs nothing yet; a tool's warning |
| 3 Error | a point, a job or a file lost; a tool's error |
| 4 Failure | something the launch cannot mend: no foreman can be submitted |
| 5 Crash | a member of the staff died |

- **Intensity** (`--log-intensity`, by name or number) says how much is kept: `silence` 0 (criticality 5 alone), `emergencies` 1 (4 and above), `standard` 2 (3 and above), `debug` 3 (2 and above), `verbose` 4 (1 and above), `traces` 5 (all). At `verbose` and above a tool's whole output is kept beside its records.
- **Packaging** (`--log-packaging`) is how it is written: `throughput` with no compression, `normal` compressed as far as costs no time, `archive` packing each point's logs into one Parquet file once its last task has ended, checked row by row before the originals go.
- **A failed tool's last lines** (`tool_tail`) are always written, as text, beside its records.
- A warning or error is recorded once with its line, and its repeats counted. `fact`, `stat` and `reason` lines go into the try's outcome in `work.db`, and `provenance.json`.
- **A block is on disk within `flush_every`**, and at once from criticality 3 on; a file cut by a kill is read up to its last whole block. Writing is in a thread, so the staff never waits on a disk.

Where the files are: [run-tree](run-tree.md). `core.logging.read` reads any of them (`.avro`, `.parquet`, `.log`, `.log.zst`), merged in the order they were written; `heimdall log`, `runs -l` and the app all use it. The numbers behind each level are in `schemas/defaults/logs.toml`. What each costs in bytes and time was measured by `python -m core.logging.costs`, which measures it again.

## A drawing's steps

`heimdall draw`, `stats` and `report` hand a `plots.progress.Reporter` down: each step (`draw`, `stats`, `report`) with its count and unit. As a Run's stage the steps go up the status pipe like a tool's; typed in a terminal they are a line rewritten in place, and in a pipe nothing. A page that fails to draw leaves its log in `logs/plot/`.
