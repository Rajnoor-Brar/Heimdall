# P7 · Docs, suites, hand-over

Design: [R42](../../design_plans/20_stats/R42_stats.md) S-27, S-28.

**P7.1 Docs** (S).
- The live docs: `docs/live/plot-numbers.md` (P1), the views' and report's (P2), rank's (P3), metrics' (P4), every `cell` read as `batch` (P5).
- The glossary's new words: batch, stat set's numbers on a page, `strata` for the bar graphs.
- References regenerated from their sources, never hand-written.
- Check: `python -m pytest -q tests/runner/test_docs.py`; `heimdall docs --drift` names nothing unexplained.
- Blocked by: P6.1.

**P7.2 Suites** (S).
- The fast suite, alone: `source gjallarhorn.sh; taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow" tests/`.
- Then the slow suite, alone: `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/`.
- **Each failure** is named against Implementation_Issues' known list (round 44's carried failures, filed at P0.2): a known one stays filed, a new one is this round's.
- **Every existing set measured once on the new stamps** (R4): on the copy and scratch Runs now; on work dirs only on the developer's order, said at the hand-over.
- Blocked by: P7.1.

**P7.3 Hand-over** (XS; ⏸).
- The Progress filled in: commits, suites with counts, the dry run's records (P6.3), the implementer's choices for the developer's yes.
- **Asked of the developer:** the script's real run (Z1), per work dir; the restat of work dirs (R4).
- The round waits for review (stage 4).
- Blocked by: P6.3, P7.2.
