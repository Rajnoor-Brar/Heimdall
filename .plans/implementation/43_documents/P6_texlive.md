# P6 · Heimdall's own TeX Live (E-4b, T1, W2)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § TeX and latexmk, T1. Invariants: a download is asked first, naming its file, source and size; never rewrite `recipes.toml` or `machine.toml` (Himinbjorg's live state): the recipe goes in the repository's `recipes/`, and Himinbjorg's copy changes only as the developer's install does.

**P6.1 The ask** (XS; ⏸).
- Measured first, nothing fetched but the listing: `install-tl-unx.tar.gz` from `https://mirror.ctan.org/systems/texlive/tlnet/` (its size from the server's `Content-Length`), and the size of the scheme and packages (`scheme-infraonly` plus the collections and packages `heimdall.sty` loads; the repository's `tlpdb` read for their container sizes).
- The developer is asked with each file, its source and the total. Nothing proceeds without a yes.
- Blocked by: P4.5.

**P6.2 The recipe** (M).
- `recipes/texlive.toml` (or a section of the base's recipe; read at pickup how the base's recipes are laid out): `install-tl` with a profile (`TEXDIR` under `~/Himinbjorg/stack/texlive/<year>`, no docs, no sources), then `tlmgr install` of a package list in TOML, `recipes/texlive_packages.toml`, holding exactly what `heimdall.sty` and latexmk need.
- Its install is detached and light (`setsid nohup taskset -c 0-5 nice -n 10 …`); its log under `forge/`.
- `gjallarhorn.sh` puts its `bin/` first on PATH when present.
- Check: the install's log; `kpsewhich` finds each listed package under the new tree.
- Blocked by: P6.1.

**P6.3 Doctor names the TeX; the same bytes** (S).
- `heimdall doctor` names which TeX is in use (Heimdall's or the system's) and its version; Heimdall's is preferred when present.
- The fixture summary typeset twice gives the same PDF bytes (P4.3's `SOURCE_DATE_EPOCH`), under Heimdall's TeX and under the system's.
- Check: `python -m pytest -q tests/runner/test_documents_tex.py` (its two-runs test).
- Blocked by: P6.2.

**P6.4 Docs** (XS). The setup guide's TeX lines in the live doc (`docs/live/documents.md` § Heimdall's TeX); `heimdall docs --drift`.
- Blocked by: P6.3.
