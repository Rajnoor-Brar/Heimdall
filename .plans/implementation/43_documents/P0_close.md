# P0 · Round 50 closed; V592 once; R43 corrected

Source: the quick review of round 50 (its Progress, 2026-12-12), and this plan's § Found while planning.

**P0.1 Round 50 closed** (XS). Work.md's stage 5, in one commit:
- **To `.plans/Notes.md`:** round 50's record, beside its P8 entry (written already): source, commits, what was built, suites, the review, the implementer's choices for the developer's yes (its Implementation_Notes).
- **To `.plans/Issues.md`:** its open items not yet filed (read its Implementation_Issues at pickup), and P8's four findings if the developer has not settled them (the rename tables against code.md, "stratum"'s two meanings, `statstable.tables` reached by tests only, the sites pages' emulated Slurm).
- **The folder:** `50_plot_side/` is untracked: archived as `~/Himinbjorg/forge/scratch/round43/closed/50_plot_side.tar.gz`, then deleted. Its index row reads closed, linking its Notes entry.
- **Links:** `grep -rn "50_plot_side" .plans docs` finds only the index's closed row.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: —.

**P0.2 V592 once** (XS).
- Round 54's spare shards take V596: `docs/live/spare-shards.md` (its summary line and its decision), `docs/MAP.md:161`, and every citation of round 54's V592 in code and plans (`grep -rn "V592" framework docs .plans`, each read: round 50's stay).
- Check: `python -m pytest -q tests/runner/test_docs.py`; the grep's V592 lines are all round 50's.
- Blocked by: —.

**P0.3 R43 corrected** (XS).
- `R43_documents.md` gets a dated note under its header: steps E-1 to E-5 and E-4b are round 43 (W1, W2), E-6 to E-8 round 57; the set's folder is round 53's (D2); a view is one PDF of pages (round 52); Jinja2 and Node are in the base. Its text is otherwise left as decided.
- Design 20's `00_Plan.md` rounds table and its Progress, the design index, and the implementation index: 43 written, 57 named.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P0.1.
