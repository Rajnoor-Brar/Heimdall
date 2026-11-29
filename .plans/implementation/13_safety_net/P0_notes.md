# P0: Notes' round records out (Q16)

## P0.1 The six round records leave Notes (XS)
- **Acceptance:**
  - `.plans/Notes.md` keeps its head, its facts section and the entry "The reviews of rounds 01–12";
  - it loses these entries: "Round 12, resolve", "The restructure rounds", "The Prompt audit's rounds", "Grand Ranking", "Canonical cards" and "Round 1".
  - A link from `Issues.md` into a removed entry is re-pointed to git: `git show <commit>:.plans/Notes.md`, the commit before this one.
- **Files:** `.plans/Notes.md`, `.plans/Issues.md` (links only).
- **Check:** `python -m pytest -q tests/runner/test_docs.py`, which resolves both files' links.
- **Seam:** `test_docs`.
- **Blocked by:** none.
- **Log:**
