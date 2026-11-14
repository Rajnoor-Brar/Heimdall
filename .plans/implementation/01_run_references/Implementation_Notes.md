# Implementation notes

Each decision made off the plan: its date, step, why and where.

- 2026-11-14, all steps · **The design files are not marked in the round's commits.** `.plans/design_plans/` is untracked in this checkout (another session's tree), so staging a design file to mark ` · closed <step>` would commit it. The marks are written in the working tree only; the Progress table here is the record. Where: `.plans/design_plans/01_run_references/`.
- 2026-11-14, 1.1 · **An id's refusal keeps today's words** (`no run '<t>'`, `N runs match '<t>'`), not `id:<t>`, so the existing tests that read them hold. Where: `cli.run_ref`.
- 2026-11-14, 2.1 · **The positional's tests are in `test_live.py`,** not `test_runs.py`: its `mixed` fixture already holds four live runs of the right kinds. Where: `test_watch_and_stop_take_a_run_as_their_positional`.
- 2026-11-14, 2.1 · **R9's hint is put before the live list, not in place of it**, so a refusal still lists the live runs (R9's "when none" case) whatever the ids end in. Where: `cli.run_ref`.
- 2026-11-14, 2.1 · **The integration test's watch reads its run's `[N]` from `heimdall runs`.** A user's live runs on the machine are numbered in a test's registry too (their sockets, unrecorded), so a fixed `1` is not the test's run. Where: `tests/integration/test_detached_runs.py`.
- 2026-11-14, 3.1 · **A worker never takes `queued-to` from its file.** The plan relied on a worker's argv always holding `--queued-to <id>` when it should wait. A detached worker with no such option (a plain `--detach`, a sweep's unqueued head) would otherwise read the file's `2` and wait for an id `2`. `config_flags` skips the key when `--worker` is set, so the index is read once, by the command typed. Where: `cli.config_flags`.
