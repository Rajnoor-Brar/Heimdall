# P2 · Prose (E-2)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § Prose (D13, D14).

**P2.1 The markup** (S).
- `documents/prose.py`: the Markdown subset (paragraphs, `- ` lists, `**bold**`, `*italic*`, `` `code` ``, links) to TeX and to HTML, escaping each output's specials (TeX: `\ { } $ & # ^ _ % ~`; HTML: `& < > " '`).
- Anything outside the subset is text, escaped, never markup.
- Acceptance: each mark both ways; each special escaped both ways; a mark left open is text.
- Check: `python -m pytest -q tests/runner/test_documents_prose.py` (new).
- Blocked by: P1.2.

**P2.2 Jinja2, terms, maths** (S).
- One environment, `StrictUndefined`, autoescape off (the markup escapes), loading `documents/templates/<section>/<slot>.j2`.
- Filters and globals: `num` (the summary's number format, today's `document.shown`), `term(name)` (from `terms.toml`, the first use in a document linking to its definition), `math(tex, unicode)` (written twice, V377).
- A missing field is an error naming the template and the field.
- Acceptance: a template renders to both outputs; a missing field is refused; a term's first use links and later ones do not.
- Check: `python -m pytest -q tests/runner/test_documents_prose.py`.
- Blocked by: P2.1.
