# P7 · Docs, suites, hand-over

**P7.1 Docs** (S). `docs/live/documents.md` whole; the glossary's new words (document, part, block, preset, recipe, finding); references regenerated (`schema/documents.toml`); `docs/MAP.md`'s row.
- Check: `python -m pytest -q tests/runner/test_docs.py`; `heimdall docs --drift` names nothing unexplained.
- Blocked by: P5.6, P6.4.

**P7.2 Suites** (S).
- The fast suite, alone: `source gjallarhorn.sh; taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow" tests/`.
- Then the slow suite, alone: `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/`.
- Each failure named against Implementation_Issues' known list; a known one stays filed, a new one is this round's.
- Blocked by: P7.1.

**P7.3 Hand-over** (XS; ⏸).
- Progress filled in: commits, suites with counts, the milestones' paths, the implementer's choices for the developer's yes.
- Every work dir's summaries are made on the engine when each is next measured; none is made by this round.
- Round 57 (the report on the engine, the gallery, the explorer) is written at this round's close.
- Blocked by: P7.2.
