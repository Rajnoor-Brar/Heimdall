# P3: the glossary, the live doc

## P3.1 The glossary rows · XS
- **Acceptance:** `docs/live/vocabulary.md`:
  - **Now holds:**
    - a glossary row for each word of the table: statistics, metric, measure, rank, tag, label, name, title, and mark if it is kept;
    - the rows no other round wrote, which are any word `docs/stable/design/glossary.md` or `model.md` defines differently from the table;
    - the list of the earlier rounds' live docs that hold their own rows (01's job, 04's stage, 05's AE and AER, 06's configuration, chain, vary and fixed), so the crystallise takes them together;
  - **No longer holds:** each stable page using a word against the table (P1.1's script run over `docs/stable/`, `--check --docs`);
  - **Decisions:** new V ids (the next free ones).

  The fast and slow suites are green, each alone.
- **Files:** `docs/live/vocabulary.md`, and the regenerated `docs/MAP.md`. P1.1's script, outside git.
- **Check:** the script over `docs/stable/` lists only the pages named in **No longer holds**; `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `-m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P2.2.
- **Log:**
  - 2026-11-29: `docs/live/vocabulary.md` written (V428–V430), MAP regenerated. The stable pages that used a Run's tag (watching, plots-across, provenance) are rewritten in this session, as the developer allowed stable edits; the glossary rows wait for the crystallise.

