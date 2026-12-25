# P4 · The close

### P4.1 The docs · S
`docs/live/cards.md`, grown with each step: **Now holds**, **No longer holds**, **Decisions** (the next free V ids), **Stable pages need** (`tool-contract`: the new `[card]` keys, the marker; `sweeps`: a card as a point, gravity; `tool-contract` again: `[card.gravity]`, and that a `render.py` is handed its settings in gravity order, to keep if its format is read top to bottom; `errand-file`: joining cards, and that their order counts (C6); `chains`: setups of one tool, now shorter; `failures`: the new refusals).

- Then `heimdall build --framework docs` for the generated pages. `docs/MAP.md` and `docs/html/pages.js` hold another session's changes today: if they still do, commit neither, and say so in the hand-over.
- **Check:** `python -m pytest -q tests/test_docs.py`
- **Log:** 2026-12-25, done: 785 passed. `docs/reference/` is committed. `docs/MAP.md` and `docs/html/pages.js` still held another session's changes; they are regenerated in the tree, with this round's lines in them, and not committed.

### P4.2 Seen for real · S
One small Demo errand in scratch, a few hundred events, two cards as two points, Pythia and Rivet: both run, their YODAs differ, a rerun runs nothing, an edit of one card reruns that point alone. **Blocked by:** the apps built on this PC; if they are not, it is left for the review and said.

- **Log:** 2026-12-25, not run: `apps/` is still not built on this PC. Left for the review.
- **Log:** 2026-12-25, run by the review with the apps built: two cards, 300 events each, Pythia then Rivet's `particle_spectra`. The two YODAs differ; a rerun wrote neither again; an edit of one card made one new library point, and the other card's was used as it was.

### P4.3 The suites and the hand-over · S
Fast, then slow, each alone ([work](../../../docs/rules/work.md) § The suites). Their counts in Progress. The report says what reruns: points whose card has `Vincia:Tune`, an allowed `include`, `Init:plugins`, or both `Tune:ee` and `Tune:pp`, and which cards are now refused.

- **Log:** 2026-12-25, run by the review at `cb7bf8fa`, each suite as three sessions with a forge of their own, not alone: another session built MadGraph 7 beside them.
  - Fast, 6,524 tests: 57 failed, 31 errors. `App_yd2rt` was a stub in that run; the tests that needed it pass with it built. The rest are not the round's: this PC's TeX lacks packages (`heimdall stack doctor`), R1's golden and graph records, two files over 800 lines, two of the shell's set-up, `test_complete`'s order, I-358, and another session's uncommitted recipes and MadGraph 7 install. All but the golden pair, the map, the ledger and the install's were run on the code before the round, and fail there too.
  - Slow, 178 tests: 8 failed, 3 errors. The errors are MadGraph 7's stamps. Five reports lack TeX; two `inproc` runs ask for four Rivet threads, which FastJet 3.6.0, built here without the SISCone patch by the developer's word, does not allow; `seed_sweep` is I-359. The last three fail before the round too.
