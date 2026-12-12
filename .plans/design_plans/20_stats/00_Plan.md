# 20 Statistics, decoupled from plot sets

Stage 2 of [work](../../../docs/rules/work.md). Source: the audit [stats](../../audits/stats/00_Index.md) (C1–C8, E1–E6, G1–G8); the developer's requests of 2026-12-03 (decouple stats and plot sets and design stats from the ground up; draw in parallel; the summary, its web pages and the report from the ground up; data, not code) and 2026-12-04 (a colour scale's least spread; redraw when a look changes; which varied quantities a legend names); the research note `.plans/Stat_metrics.md`. Four of the audit [data in code](../../audits/data_in_code/)'s findings are homed here (§ Data, not code).

**Status:** gates 1, 2, 3 and 3b answered (2026-12-03 and 04); this page and the four round files are the design. **Approved 2026-12-04** (the developer's order to write the implementation plans, confirmed in the gate of that day: round 40 now, 41–43 each at the previous close). Nothing is built before the developer's order.

## What it makes

Today a number belongs to a drawn page: (plot set, batch, object, curve), and each page measures and ranks itself. After this plan:

- **A number belongs to a point on an observable, seen through a lens,** measured once per Run. A **stat set** chooses points and observables and says how to weigh and aggregate them; **analyses** turn its numbers into tables; **views** draw those tables. Plot sets only read numbers.
- **Every drawing is a job in one graph per command,** drawn in one pool, and redrawn when its own resolved look changes, without re-measuring.
- **Plot, stats and documents share one look vocabulary** (the key names, types and accepted values) and keep their own values.
- **The summary, its web pages and the report are one document engine,** typeset by latexmk.
- **A legend entry names the varied quantities chosen for it,** independent of how the curves look; **a quantity is shown by its label**, never its slug, wherever a reader sees it.

## Rounds

Four implementation rounds, in this order (R1). Each round's design is its file here. Round 40 is written in full as an implementation round now; rounds 41–43 each when the one before it closes (R5), re-verified against the code the previous round leaves. Inside a round the session works autonomously to its end (R3, A16): a milestone is a checkpoint, its state written where the next session reads it, not a pause. The ask-first items (a download, the real rewrite of work dirs' configs, a rebuild) are still asked.

| Round | Design | Builds | Closes |
|---|---|---|---|
| 40 · Legend and labels | [R40_legend](R40_legend.md) | `[legend] names` and a set's `legend.names`; a key line for a hidden quantity with a look; `[quantities.<q>] label`, shown wherever a quantity is named to a reader | the developer's 2026-12-04 requests; L1–L8 |
| 41 · Drawing and looks | [R41_drawing](R41_drawing.md) | compute, then draw; one job graph and one forkserver pool; drawing stamps by resolved look, `--redraw`; the look vocabulary `schema/look.toml`, `look.resolve(owner, layers)`, `framework/stats/style.toml` | K10; G1–G7, R2, S1 |
| 42 · Stats' numbers, 44 · Stats' views, 50 · Stats on the plot side | [R42_stats](R42_stats.md) (phases 1–4: 42; 5: 44; 6–7: 50) | lenses, measurements, the Run table, stat sets, the cube, the chain, analyses, forms and views, `min_spread`, plot reading numbers, the rewrite script, new metrics | C1–C8, E1–E6, G1–G8; A1–A17, K1–K8, K11, F1–F13, V1–V30, Q1–Q8 |
| 43 · Documents | [R43_documents](R43_documents.md) | the document engine (model, sections, Jinja2, one HTML shell and `heimdall.js`), latexmk and lualatex, Heimdall's own TeX Live, the explorer, the report on the engine | D2–D6, D9–D22, T1; data in code A1–A3 |

Round 42 needs round 41's pool and stamps; round 44 needs round 42's tables; round 50 needs round 44's views; round 43 needs them all (X1, 2026-12-05: R42 split in two, 43 after 44; Y3, 2026-12-05: round 44 split again, 48 after 44, 43 after 48; 2026-12-08: "48" is round 50, the number 48 taken by another session's round). Round 40 touches only plot.

## Invariants (each a test, in the round that builds it)

- **I1** A measurement depends on its point's YODA object, its lens (reference resolved) and the measure code, nothing else: never on another point, a page, a set or a look.
- **I2** A point is once in a set's leaderboard (once per stratum with `within`).
- **I3** Every number written has its choice in the method record (V281; "transparent numbers"): a key, flag or default that moves a number moves the record.
- **I4** Presenters compute nothing: a view, a page's legend or a document reads an analysis's table.
- **I5** Same inputs, same bytes: seeded resampling, sorted keys, fixed digits; a drawing the same bytes at 1 and at N workers.
- **I6** Statistics never enter an identity, a point's record or a rebuild (invariants: Ask first).
- **I7** Intrinsic metrics are Run-level; pooled ones (against the set's ensemble: band depth, the ensemble reference) are set-level, computed in the set, never in the Run table.

## Data, not code (the developer's, 2026-12-03; D1, D3, D5)

**The rule.** A value someone could want different, or that a doc states, lives in a TOML file and is read. Code holds logic and names. It covers default looks, spacing, sizes, colours, strokes, layouts, section orders, prose and messages.

- **Looks:** one vocabulary, each owner's values ([R41](R41_drawing.md) § Looks). Plot's in `plot/style/base.toml`, stats' in `framework/stats/style.toml`, documents' in `framework/documents/style.toml`; none reads another's values.
- **A number that moves a result** goes into the numbers stamp and the method record when it moves into TOML (a threshold, a cost's knee, a default metric list). A look (a colour, a width, a margin, `min_spread`) is in a drawing stamp only.
- **A method's constants stay in code, named, with their reason** (D5), listed in the generated docs: 1.4826 (the MAD's normal scale), 1e-12 (the parity tolerance). The line: if changing it gives a different but valid method, it is data; if it gives a wrong one, a constant.
- **Every TOML file has a schema.** A typo is refused naming the key; the reference docs are generated from the schema; a key no code reads fails a test (as `test_style_read.py` does for `base.toml`).
- **Messages** in a catalogue, `framework/schema/messages.toml`, in TOML (D3): `[plot] page_failed = "{set}: {page} failed: {error} (log: {log})"`, called as `say(M.plot.page_failed, set=…)`. Tests: every id used exists, every entry is used, the placeholders match. The docs' "what it says" tables are generated from it.
- **Scope (D1):** this plan's new code obeys the rule from its first line (forms, views, documents, the chain's choices, the looks). The rest of the framework (about 1,300 messages, 47 colours, 115 lengths, four CSS blocks, `RANKS` → `schema/ranks.toml`) is the data-in-code plan's, numbered when written. This plan takes that audit's A1 (the preamble's strings), A2 (the report page's CSS and JS), A3 (the viewer's CSS and JS) and B1 (the statistics' words): round 43 retires A1–A3, round 42's metric registry rewrites B1.

## Always / Never

- **Always** a number's choice in the record; a test that fails if a key moves a number and not the record, extended to every chain step and analysis.
- **Always** the default chain byte-equal to today's on rows today ranks identically.
- **Always** a look change redraws what it touches and re-measures nothing; a statistic's change re-measures or re-ranks, and redraws what reads it.
- **Always** the cube on numpy. scipy, pandas (in `stats/` only, lazily) and statsmodels serve the analyses, Jinja2 the documents, Node the explorer's tests. No other package without asking; any package after a dry solve that moves no library.
- **Never** a measurement that reads another point (but the set-level pooled ones, I7).
- **Never** a presenter's own mean (I-156).
- **Never** a plot key read by stats or documents, or the reverse (S1).
- **Never** a pool but round 41's.
- **Never** write a work dir but its Runs' `results/` and `.cache/`; never rewrite configs but by round 42's script, on the developer's order, after its dry run.

## Assumptions (correct any)

- A sweep is tens to a few thousand points; observables tens to a few hundred per Run.
- Every reference comes from the Run's data map (`[plot.data].map`, `rivet:<Analysis>`) or a point of the same Run; the ensemble is a diagnostic.
- 2D objects (heat maps) stay unmeasured.
- Merged curves: a stat set that wants a mean of points names `merge` itself, with the plot sets' grammar and files; its row is a point of its own.
- Across Runs (`<A>/<E>/across`): a stat set over an errand's Runs is the same machinery with `run` as a quantity.

## Not yet specified

Each round's own list is in its file. Across rounds: nothing.

## Decision log

- 2026-12-03: drafted. Gate 1 answered (A1–A17). The developer's clarifications (K1–K6), the two drawing pipelines (F1–F13), packages; the ensemble reference a diagnostic only. Heat grids, not contours (K7); forms and compositions under views (K8: 12 forms, 7 compositions). Data, not code (K9); drawing in parallel (K10); one document engine.
- 2026-12-04: the developer's requests: `min_spread` (K11), redraw when a look changes (G5–G7), legend names (L1–L4).
- 2026-12-04: gate 3 answered as recommended but: `chebyshev` not added; V7 asked again; Overleaf dropped, latexmk a core tool; stats' looks under `[stats]`, apart from `[plot]`; the heat matrix's rest quantities paired on its axes, 8–12 entries an axis.
- 2026-12-04: gate 3b: R2 this plan builds the look vocabulary and merge in round 41, minimal; R5 round 40 written now, 41–43 each at the previous close; Q6 the rewrite script written, tested and dry-run on every registered work dir in round 42, the real run on order; Q3b average the quantity with the fewest values, said in the footer; V7b `duet_slices`, `observable_bars`, `metric` and `distribution` on, web page only; T1 Heimdall's own TeX Live in round 43, system TeX checked until then; S1 plot, stats and documents share key names, types and accepted values, never values.
- 2026-12-04: the developer's: `[quantities.<q>] label`, so stats' axes (and every reader-facing text) need not show slugs; in round 40; L5–L8 asked.
- 2026-12-04: approved; L5–L8 as recommended; `legend.names` an errand page key (N1), a hidden quantity's key as a title line and an entry per value (N2). Round 40 written as `.plans/implementation/40_legend/`.
- 2026-12-04: the developer's order "do implementation planning for next round": round 41 written (closed 2026-12-05 by round 42's P0.4; its record in [Notes](../../Notes.md#round-41-drawing-and-looks-2026-12-04-to-05-stages-3-to-5)), overriding R5; its own choices W1–W8 taken as recommended.
- 2026-12-05: the developer's: R42 split, its phases 1–4 round 42, 5–7 round 44, before 43 (X1); the base's packages authorised on a clean dry solve (X2); one real study's copy for the milestones (X3); V7b's narrow defaults (X4); today's stats drawings kept on the new numbers (X5); old configs bridged until round 44 (X6). Round 42 written as `.plans/implementation/42_stats/`.
- 2026-12-05: the developer's, at round 42's review: the five analyses round 42 could not build (PyPI) on numpy, held to scipy and statsmodels by skipped tests (Y1); old format-3 folders removed by the stage (Y2); round 44 split, R42's phases 6–7 round 48, 43 after 48 (Y3); the drawing pass its own row (Y4); the Run table kept CSV (Y5); views in their folders and the summary (Y6). Round 44 written as `.plans/implementation/44_views/`.
- 2026-12-12: the developer's, writing round 43: R43 split, E-1 to E-5 and E-4b round 43, E-6 to E-8 round 57 (W1); Heimdall's own TeX Live in round 43, its download asked at its step (W2); `heimdall.js` tested by Node (W3).
- 2026-12-04: restructured: this page the contract, one design file per round (R40–R43); the gate pages, the clarifications, the views page and the phase pages folded into them and removed.

## Progress

- [x] Audit (`.plans/audits/stats/`)
- [x] Gates 1, 2, 3, 3b answered
- [x] This page and the round files written to the answers
- [x] Approval (2026-12-04)
- [x] Round 40 written as an implementation round
- [x] Round 41 written as an implementation round (2026-12-04, the developer's order, before round 40's review)
- [x] Round 41 built and reviewed (2026-12-05)
- [x] Round 42 written as an implementation round (2026-12-05; R42's phases 1–4; 5–7 are round 44)
- [x] Round 42 built and reviewed (2026-12-05: three defects, fixed by round 44's P0)
- [x] Round 44 written as an implementation round (2026-12-05; R42's phase 5 and round 42's S-16; 6–7 are round 48)
- [x] Rounds 44 and 47 (Slurm watch) quick-reviewed; round 50 written as an implementation round (2026-12-08; R42's phases 6–7, the developer's Z1–Z3)
- [x] Round 44 closed in round 50's P0.2 (2026-12-08; its record in [Notes](../../Notes.md#round-44-stats-views-2026-12-05-to-08-stages-3-to-5))
- [x] Round 43 written as an implementation round (2026-12-12; R43's E-1 to E-5, E-4b; E-6 to E-8 are round 57)
- [x] Round 43 built and reviewed (2026-12-12: no defect); round 57 written (2026-12-12; R43's E-6 to E-8 and R42's A14, the developer's U1–U3)
- [ ] Rounds 40, 41, 42, 44, 50, 43, 57 built and closed
