# Round 58 · Postponed

Each item read and not built, and why.

- **I-82, the Mac's rebuild and suites:** on the developer's Mac, by the developer, after P7's pin lines; this round
  cannot reach it.
- **The lab PC's LHAPDF rebuild** (gate 8): at the next ordered build, with I-209's.
- **I-55, I-56:** the stack builder as a library and one registry: advanced by `recipe.py`, `install.py`, `progress.py`,
  `stack/.stamps/exports`; not closed.
- **I-57, downloads out of `forge/`:** the `downloads` setting makes it a one-line change; the move needs the developer's yes.
- **P3.4's newer releases:** FastJet 3.5.3, Rivet 4.1.5, YODA 2.1.5 and ROOT 6.42.00 are not in the lab PC's cache, so
  their patches were not run here (no download: ask-first). They were made on those releases by the Mac's build; the
  older releases' patches were checked (Implementation_Notes).
- **The recipes' `gb` and `minutes`:** the keys exist (P5.3) and the summary counts them; no recipe gives them, and none
  is invented here. P5.5 records each package's real minutes in its stamp; the values follow from a build.
