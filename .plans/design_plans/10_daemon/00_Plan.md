# 10 · A daemon: not built; lazy imports instead

Stage 2, design plan. Source: audit [07](../../Audit/07_Daemon.md) (the full design, with its discussion), answered 2026-11-13 (Q7.1, Q7.2). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

## Vetting, now with numbers

The audit's verdict held on reasoning alone; it holds on measurement too. Measured today on the lab PC, warm, three times each:

| Call | Time |
|---|---|
| `python3 -c pass` | 16 ms |
| `heimdall where` | 197–301 ms |
| `heimdall runs` | 204–245 ms |

`python -X importtime framework/bin/run where`:

| Import | Cumulative |
|---|---|
| `runner.cli` | 87 ms |
| of which `runner.cluster` | 45 ms |
| of which `runner.tools` (via cluster) | 27 ms, `runner.config` 15 ms |
| of which `runner.setup` | 9 ms (`urllib.request`, `http.client`) |
| `pathlib` | 10 ms |

So a trivial call is about 200–250 ms. About 100 ms of that is imports, and the rest is the command's own work and the shell wrapper. The audit's bar was "revisit the daemon only if, after the cheaper steps, a trivial call still costs more than about 300 ms". It already costs less than that before any of them.

**What a daemon would save:** at most the imports, about 100 ms a call. **What it would cost:** a second code path for every command, fork safety with numpy and YODA, a fingerprint that must be complete or old code decides what reruns (the worst failure for this tool), idle processes per checkout, and a first call slower than today (audit 07, "What makes it hard", "Against it").

**Verdict: not built** (Q7.1). This folder holds only the cheaper step, and the decision note.

## Decisions taken

| Id | Decision |
|---|---|
| Q7.1 | **The daemon is not built.** The measurement is done (above); the cheaper steps become an issue |
| Q7.2 | **The design becomes one decision note** among the architecture's: considered, not built, why, and when to look again |

## The decision note (written at the close)

In `docs/stable/design/decisions/architecture.md`, at most 300 characters (writing rules), with the next free id:

> **V3xx** No Heimdall daemon: a trivial call costs 200–300 ms, about 100 ms of it imports (2026-11-14), and a daemon's stale code could decide what reruns. Lazy imports first. Look again if a trivial call exceeds 300 ms after them. Gave up: ~0.1 s a call.

The audit's full design (07) is kept in git, at the commit that deletes it, which the note's record names.

## The cheaper step: lazy imports (an issue, not a round)

Written into `.plans/Issues.md` at the close, P3:

> **Lazy imports in `cli.py`.** `heimdall where` costs 200–300 ms, and `runner.cli` imports `runner.cluster` (45 ms) and `runner.setup` (9 ms, pulling in `urllib` and `http.client`) at its top for every command. Import them inside the commands that use them, as I-50 does for numpy, YODA and matplotlib. **Done when:** `python -X importtime framework/bin/run where` shows neither, and `heimdall where` is under 150 ms warm on the lab PC.

Also folded into that issue, from the audit's "Cheaper first": TAB completion from a cache, measured first (`heimdall __complete heimdall run ` timed), since completion is where a delay is felt most.

## Always / Never

- **Never:** a daemon, a zygote or a socket server in this cycle.

## Progress

| Item | Status |
|---|---|
| measurement | done, 2026-11-14 (above) |
| decision note | at the close |
| lazy-imports issue | at the close |
