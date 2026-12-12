# Round 58 · Implementation notes

Each decision made off the plan: its date, step, why, and where it is stated.

- **2026-12-12 · P0.1 · `py.py` deleted.** A PLY parser table (MadGraph's UFO reader writes `parsetab`-like files into
  its working directory) was committed at the repo's root in `b5d8c250`; it shadowed pytest's `py` module, so no pytest
  ran from the root. Not in the plan; found running P0.1's check. In the commit `37efd2fa`.
- **2026-12-12 · P0.2 · `pdf_sets`: what "needed" took.** The developer's 29 sets plus the six that the repo reads
  (grep over `standard.toml`, `tests/`, `framework/schema/run.toml`): `CT14lo`, `CT10`, `cteq6l1`, `CT14nlo`, `CT18NLO`,
  `PDF4LHC21_40`. The old list's others (`CT18NNLO`, `MSTW2008lo*_nf3/nf4/nf4as5`, `nNNPDF30_nlo_as_0118_A208_Z82`) are
  read by nothing in the repo and are left out; a work dir's configs may name them (the old comment said "the configs"):
  for the developer, in `Notes.md` at the close. The `pdfsets` digest moves (`build_stack.py:775`): `changed` on the lab
  PC; its rebuild is `lhapdf install` of the added sets.
- **2026-12-12 · P0.3 · LHAPDF's sets go to `{install}/data/LHAPDF`, not `{install}/pdfs`.** Read in LHAPDF 6.5.6's
  source (the lab PC's cached tarball): `configure.ac` has no `--with-pdfsets-path` (autoconf ignores it), and
  `src/Makefile.am:34` compiles `LHAPDF_DATA_PREFIX=$(datadir)`, so `--datadir={install}/data` gives the data folder
  `{install}/data/LHAPDF`; `bin/lhapdf:242` installs into `paths()[0]`. LHAPDF's `exports` names that folder only
  (the plan said `{install}/pdfs:{install}/data/LHAPDF`). `--with-pdfsets-path` stays (gate 2: the args kept) and does
  nothing: for the developer, in `Notes.md` at the close. `pdfsets` needs no `env`: the build's environment drops
  `LHAPDF_DATA_PATH` (`clean_environment`), so `lhapdf install` takes the compiled folder.
