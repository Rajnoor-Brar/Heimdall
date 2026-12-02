# Round 38: implementation notes

Each decision made off the plan: its date, step, why and where.

- 2026-12-02, P2.1: `cluster.submissions` matches a `jobs.toml` by its `configuration` key **and** its `config` (the errand file's path), not the key alone: two errand files sharing `[errand].name` in one Assignment would otherwise see each other's submissions. In the live doc's V510.
- 2026-12-02, P2.1: a Run given by name is found with `record_of(..., need_snapshot=False)`: a submission's Run always has its config/, and the snapshot is not what is read.
