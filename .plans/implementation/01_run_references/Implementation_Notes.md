# Implementation notes

Each decision made off the plan: its date, step, why and where.

- 2026-11-14, all steps · **The design files are not marked in the round's commits.** `.plans/design_plans/` is untracked in this checkout (another session's tree), so staging a design file to mark ` · closed <step>` would commit it. The marks are written in the working tree only; the Progress table here is the record. Where: `.plans/design_plans/01_run_references/`.
- 2026-11-14, 1.1 · **An id's refusal keeps today's words** (`no run '<t>'`, `N runs match '<t>'`), not `id:<t>`, so the existing tests that read them hold. Where: `cli.run_ref`.
