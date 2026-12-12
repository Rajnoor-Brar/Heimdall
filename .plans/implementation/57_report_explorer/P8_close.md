# P8 · Docs, suites, the dry run, hand-over

**P8.1 Docs** (S). `docs/live/documents.md` whole; the glossary's words (gallery, explorer, recorded mode) for the stable glossary listed; references regenerated (`schema/documents.toml`, `schema/report.toml`); `heimdall docs --drift`.
- Check: `pytest -q tests/runner/test_docs.py`.
- Blocked by: P3.3, P4.2, P7.4.

**P8.2 Suites** (S). The fast suite alone, then the slow suite alone, `taskset -c 0-5 nice -n 10`, the `pytest` binary (`py.py`, I-from P0.1). Each failure named against the known list; a new one is this round's.
- Blocked by: P8.1.

**P8.3 The dry run** (XS; ⏸ U2). `stats_forms.py --dry-run` over every work dir in `workdirs.toml`, read only, its records under `forge/rewrites/stats_forms/records/<time>/`. Shown to the developer with each work dir's count by old key; the real run asked, one work dir at a time, each verified.
- Blocked by: P3.2, P8.2.

**P8.4 Hand-over** (XS; ⏸). Progress: commits, suites with counts, the milestones' paths, the dry run's records, the implementer's choices. Every work dir's sets are measured once more when next run (D4); none by this round.
- Blocked by: P8.3.
