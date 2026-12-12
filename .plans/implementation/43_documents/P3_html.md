# P3 · The HTML walk, the shell, heimdall.js (E-3, W3)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § The web pages (D15, D17, D20, D21); § The contents.

**P3.1 The walk and the shell** (M).
- `documents/html.py` walks the tree into one page through `documents/web/shell.html.j2`, the shell's kind `document` (gallery and explorer: round 57).
- **The shell:** a header with breadcrumbs (work dir › assignment › set) and the set's links (plots ↔ summary); a footer with Heimdall's version, the date and the stamp; light and dark following the system, with a toggle.
- **The CSS** comes from `documents/web/style.css.j2` and the documents' looks (R41 § Looks), inlined with the script (D15): no `assets/` folder.
- **Figures** are SVG, PNG past `[web] svg_max_kb` (default 400, a key in the schema and base TOML), each linked to its PDF, SVG, PNG and CSV (D17).
- **The contents:** a sidebar with the tree's numbers; each section linking to its page in the PDF (`summary.pdf#page=N`, N from the typeset's `.aux`, P4.3).
- Acceptance: the fixture's page holds every section in the tree's order; every `id` is unique; every internal link resolves; the contents' anchors are the sections' ids.
- Check: `python -m pytest -q tests/runner/test_documents_html.py` (new).
- Blocked by: P1.3.

**P3.2 heimdall.js** (S).
- `documents/web/heimdall.js`: one classic script, no library, behaviours by data attribute. This round: `data-sort` (today's `webpage.py` sort: numbers as numbers, blanks last, bands kept, pinned rows last), `data-toc`, `data-figure`, `data-keys`, `data-theme`. `data-copy` and `data-explorer` are round 57's.
- `localStorage` is read inside `try`; the page works the same without it.
- Its logic (the sort's order, the contents' current section, the theme's choice) is in plain functions exported when `module` exists, so Node can test them and a browser ignores it.
- Check: `python -m pytest -q tests/runner/test_documents_html.py`.
- Blocked by: P3.1.

**P3.3 Node's tests** (S; W3).
- `tests/js/heimdall.test.js`, `node --test`: the sort on numbers, blanks, bands and pinned rows; the current section from scroll offsets; the theme from a stored choice or none.
- `tests/runner/test_documents_js.py` runs them when `node` is on PATH, and is skipped naming it otherwise.
- Check: `python -m pytest -q tests/runner/test_documents_js.py`.
- Blocked by: P3.2.

**P3.4 Milestone: the fixture page** (XS). `forge/scratch/round43/fixture/summary.html` written from the fixture tree; its path in Progress, for the developer to open if they wish.
- Blocked by: P3.3.
