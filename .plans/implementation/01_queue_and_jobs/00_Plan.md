# Round 01: the queue and a job's verbs

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), file 03 (all), with 2.3, 2.5, 6.5, 7.4 (`offered`/`act_on`), 7.2 (the double socket query, N11), 7.6 (`refuse_unreachable`), 8.1 (the JOB half) and 8.5. Written 2026-11-16 against `fc70439`. **Approved:** 2026-11-16, with the second gate's recommendations ([the index](../00_Index.md)).

## The gate

From the index: Q2.2 and G7 (the flags of `runs`, with `watch` and `stop` as aliases), Q3.1 (last in the queue), Q3.2 (`stop`, `cancel`, `forget`), Q3.3 (`--priority`, `--prioritise`), Q8.1 (`JOB`), and G5 (the work-dir rewrite). N11: `runs -s` asks the watch sockets once (the audit's 7.2 found the second query and proposed leaving it). The index's assumptions 1–4, 6 and 7 stand.

## Found while planning

- `--queued-to` takes the run named as the predecessor, not the queue's tail: `queue_run` → `_queued_fields(target.id)` (`cli.py:1276-1328`). That is the cause of the audit's 3.1 fork.
- A waiting worker reads one ask file, `runs.queue_file(id)`, and `queue_asked` accepts only `"dispatch"` and `"forget"` (`runs.py:576-593`). The ask file is the one way another process changes a waiting run, because an entry has one writer. `--priority` and `--prioritise` need a third ask that changes the predecessor: `behind`.
- A Ctrl-C (SIGINT) on a waiting worker ends it `stopped` and **holds** its followers (`wait_turn`'s `except KeyboardInterrupt`, `cli.py:1491-1494`). This is the only path by which a queued run is "stopped" today, and nothing in the CLI reaches it, because `cmd_stop` finds jobs only through watch sockets (`cli.py:1624`), which a waiter has not yet opened.
- `offered()` gives a queued or held run `d s f` (`cli.py:2980-2981`), so `s` is offered and fails (the audit's 3.6).
- A `[heimdall]` key is matched as the option is typed, with `-` turned into `_` (`heimdall_flags`' `dest_of`, `cli.py:3923`). So both spellings pass, for every key, not only `queued-to`.
- `watch` and `stop` take a config and a configuration, `--pid N` or `-i RUN` (`cli.py:278-287`, `361-367`). `runs` takes its actions as flags in one mutually exclusive group (`cli.py:288-316`). `--jobs M` works only beside `-i N`.
- The queue's place is appended to the state line's parts (`house.py:766-768`), and the predecessor is inserted as `after <job>` (`:764-765`).
- **Moving the queue's commands out of `cli.py` whole would make an import cycle.** `queue_run` needs `cli`'s `run_ref`, `_begun`, `_answered`, `_with_option` and `stages_of`; `queue_sweep` also needs `follow_worker`; `resume_queue` needs `relaunch_entry` and `_snapshotted`; `forget_run` and `dispatch_run` need `run_ref` and `refuse_newer` (an AST walk of `cli.py`, 2026-11-16). `wait_turn`, `_queue_say` and `_queued_fields` need nothing from `cli`. So P1.1 moves the queue's **rules** and leaves its **commands** in `cli`.
- `cancelled` and `forgotten` are already verdicts in `runs.STATES`, and both are in `GIVES_TURN` (`runs.py:53`, `:58`). Old entries in the live registry hold `forgotten`.
- Every new runner module needs a rank in `RANKS` (`framework/runner/__init__.py`), or `test_every_runner_module_has_a_rank` fails.
- `docs/reference/commands.md` is generated from the parser (`docs.generated`, `docs.py:275`), and `test_the_generated_pages_are_current` fails until it is regenerated.
- The old forms (`watch CONFIG`, `--pid`, `-i`, `--forget` on a queued job) are used by `tests/runner/test_queue.py`, `test_runs.py`, `test_live.py`, `test_detach.py`, `test_plot.py`, `test_workdirs.py`, `test_complete.py`, `tests/integration/test_detached_runs.py` and `test_gates_parallel.py`. They are also used by 12 stable pages, among them `run-queue`, `watching`, `runs-listing` and `live-runs`.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the queue module](P1_queue_module.md) | the queue code lives in `runner/jobqueue.py`; `--queued-to` puts a job last; a `behind` ask moves a waiter | gate | M |
| [P2 priority](P2_priority.md) | `--priority` and `--prioritise` give the audit's 3.2 and 3.3 orders | P1 | S |
| [P3 the verbs](P3_verbs.md) | the state × verb table test passes: every verb offered works, every other is refused with its way on | P1 | M |
| [P4 the runs command](P4_runs_command.md) | `runs -w`, `-s`, `--cancel`, `--prioritise`, `--jobs JOB M`; `watch` and `stop` as aliases; one `JOB` type | P3 | M |
| [P5 the view, the words, the rewrite](P5_view_words_rewrite.md) | the queue's place on the first line; no "queued after" or "predecessor" in user strings; `[heimdall]` keys snake_case; the work dirs rewritten or nothing to rewrite | P4 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **The live doc** is `docs/live/job-queue.md`, which P1 creates. Its front matter:
  - `id: live-job-queue`;
  - `affects: run-queue, watching, runs-listing, live-runs, glossary`;
  - no `issue`, since no issue holds this work.
- **The audit's marks:** a finding is marked ` · closed 01/<step>` once every step it maps to is done.
- **No ask-first item** is in this round, so a decision the plan does not cover never touches one.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| The module's name | `runner/jobqueue.py` | `queue.py` would shadow the standard library's `queue` for any module that imports it absolutely |
| What moves to it | the queue's rules: `wait_turn`, `_queue_say`, `_queued_fields`, the tail and head lookups, and the ask writers (`ask_dispatch`, `ask_cancel`, `ask_behind`, `ask_hold`, `prioritise`) taking a **resolved** `RunEntry`. The commands (`queue_run`, `queue_sweep`, `resume_queue`, `forget_run`, `dispatch_run`, `cancel_run`) stay in `cli`, resolve the JOB with `run_ref`, then call it | it imports only `runs` and `errors`, with no cycle (Found while planning); the commands move with I-35's session module in round 05 |
| Its rank | 3 in `RANKS`, beside `library` and `record` | above `runs` (1), below `cli` (5) |
| A cancelled job's verdict | `cancelled`, with `left_queue = True` | the word is already a verdict (`runs.STATES`) for a job ended unrun by request |
| Old `forgotten` entries | read and shown as they are; no new entry gets the verdict | the registry is live state, not a config, so this is not legacy support of a form |
| Concurrent `--queued-to` | `runs.queue_lock()`, an `fcntl.flock` on `<runs folder>/.queue.lock`, held while the tail is read and the new entry written, and while `--priority`/`--prioritise` write their asks | "last" read by two processes at once forks the queue again (index assumption 6) |
| How a waiter's predecessor is changed | a `behind` ask, `{"ask": "behind", "to": ID}`, in the same ask file; the waiter applies it, writes `queued_to` in its own entry, then unlinks the file | it keeps the one-writer rule, and the waiter already polls the file every `QUEUE_POLL` |
| A stopped running job's followers | start in turn, as after a failure; `runs -s JOB --hold` writes a `hold` ask to each direct follower **before** it sends SIGINT | Q3.2; asking first means the follower never sees "stopped" without its hold |
| SIGINT on a waiting worker | means cancel: it leaves unrun (`left_queue`) and its followers move up | Q3.2: a queued job never ends "stopped"; one verb has one effect |
| `stop` or `forget` on a queued job | refused, with the hint `heimdall runs --cancel JOB` | scorched earth: one verb per effect, and no alias |
| `[heimdall]` key spelling | snake_case only (`queued_to`, `no_plot`); a dashed key is unknown, with `did_you_mean` | the audit's 6.5 and 8.8: every other TOML key is snake_case |
| `--jobs` | `runs --jobs JOB M` (`nargs=2`) | G7; `-i` then has a single role, the prompt |

## Always / Never

- **Always:** test the queue in `tests/runner/test_queue.py` with real `runs.RunEntry` objects (`RunEntry.parse`), a scratch `HEIMDALL_RUNS`, and `time.sleep` patched; re-point any test that patches `cli.<name>` to `jobqueue.<name>` in the commit that moves the name.
- **Never:**
  - signal a real process in a test;
  - change `runs.RunEntry`'s stored field names beyond what this plan names (old entries in the live registry must still parse);
  - touch `watch.py`'s rendering (round 02);
  - write into the live registry `~/Himinbjorg/runs/` from a test.

## Progress

| Phase | Status |
|---|---|
| P1 | done 2026-11-23 (`e3a8ee6`, `9f3c85d`, `853aa81`) |
| P2 | done 2026-11-23 (`69ec63f`, `233000c`) |
| P3 | done 2026-11-25 (`036db70`, `f626f7e`, `7e92fed`) |
| P4 | done 2026-11-25 (`55e3249`, `df99cc4`, `d094eea`) |
| P5 | done 2026-11-25 (`a8d5ad7`, `ed77bf9`, `cb7ef52`; P5.4 nothing to rewrite). Round 01 built: next, its review by another session |

## The ledger

| Audit finding | Step |
|---|---|
| 03 3.1 the fork | P1.2 |
| 03 3.2 `--priority` | P2.1 |
| 03 3.3 `prioritise` | P2.2 |
| 03 3.4 the place on the first line | P5.1 |
| 03 3.5 the words | P5.2 |
| 03 3.6 `stop` on a queued job | P3.1, P3.2 |
| 03 3.7 a verb per effect | P3.1–P3.3 |
| 02 2.3 a job's life in `runs` | P4.1, P4.2 |
| 02 2.5 the reference's help, once | P4.1 |
| 06 6.5 one spelling | P5.3 |
| 07 7.1 `queue.py` out of `cli.py` | P1.1 |
| 07 7.2 `stop -i`'s double socket query | P4.1 |
| 07 7.4 `offered`/`act_on` | P3.3 |
| 07 7.6 `refuse_unreachable` | P4.3 |
| 08 8.1 JOB | P4.1 |
| 08 8.5 the queue's words | P5.2 |
