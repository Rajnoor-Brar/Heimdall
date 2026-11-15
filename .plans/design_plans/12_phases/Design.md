# 12 · Design spec

## Q1 · Fast configuration

- **`paths.find_work`** (`paths.py:218`) memoised per process on the start directory (a `functools.cache` keyed by `Path.cwd()` and the `HEIMDALL_WORK` value), since 13 521 calls find one answer. Tests that change directory clear it (a fixture).
- **The covering set** (`tools.covering_points(points, quantities)`): greedily, the point that adds the most unseen (quantity, value) pairs, until every pair is seen. `build_plans` runs `check_cards` on those plans only, and marks the others `card_checked = False`.
- **At a point's start** (`execute.run_point`, before its first tool), a plan with `card_checked = False` runs `check_cards`; a refusal fails the point with the checker's message, its cause `card`.
- **Target check:** the 480-point configuration, from a scratch copy of its configs, under 3 s.

## Q2 · `configure()` · closed 2.1

```python
def configure(args, errand, keys) -> list[Configured]   # one a configuration: its Planned, its Run, the answer, its id
def commit(configured) -> None                        # writes config/, the removals, the entry; nothing on --plan
```
- `cmd_run` (`cli.py:925-941`) calls `configure` before every branch: in-process, `background`, `queue_run`, `queue_sweep`. `queue_run`'s and `queue_sweep`'s own `build_plans` loops (`:1071`, `:1123`) go.
- The worker's argv gains `--configured <id>` (suppressed in help), and the answer of 11's question.

## Q3 · Execution from the records · closed 3.1

- The worker loads the Run's snapshot (`cli.py:2950-2972`, the path `heimdall run <A>/<E>/<R>` takes), plans with `check_cards` off, and compares each identity with `config/<point>/point.toml`. A difference is a failed point, cause `changed`, before any tool runs.
- **The entry:** `commit` calls `runs.begin(id, fields)`; the worker, with `--configured <id>`, updates it (pid, log) rather than beginning one. `_begun` (`cli.py:1085`) waits for the worker's pid in the entry, as it waits today for the entry.

## Q4 · The rest · closed 4.2

- `--resume-queue` (`cli.py:286`): configures each lost run again from today's configs, then queues them.
- `heimdall plot` (03 P5): `configure` = load the plot document, check its sets and pages, check the lock is free; execution = the drawing.
- `heimdall cluster`: submission calls `configure` and `commit`, then submits; its jobs execute from the Run's records.
