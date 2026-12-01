# 16 · matplotlib only

**Stage:** 2, design plan. **Status:** all four goals drafted to steps 2026-11-30; gates 1–3 answered 2026-11-30 (below); approved 2026-11-30, and its steps moved into [implementation rounds 22–35](../../implementation/00_Index.md) the same day, which own them now. **Source:** the developer's request of 2026-11-30 (the four goals and the twelve items below).

## The request

1. Decommission ROOT as the rendering engine.
2. Make every visual backend matplotlib alone, optimised for it, with no ROOT compatibility kept.
3. Expand what mpl can do, its speed and how intuitive it is (the twelve items; the research files `.plans/RootVmpl.md` and `.plans/Matplotlib.pdf`, read only once goals 1–2 are designed).
4. Optimise the statistics engine's number crunching.

The twelve items (goal 3, phase files to come): 1 tick labels touching the frame edge at the pads' joint · 2 legend scaling, fill types · 3 Rivet reference objects in `overlay` · 4 curve fitting · 5 axes grids · 6 several error pads · 7 categorical histograms · 8 integer bins and their placements · 9 the fixed quantities shown on the page · 10 padding between the legend's title and its entries · 11 per quantity value, its five best points · 12 per page, its own best points, leaderboard and marginals · and (2026-11-30) a `--no-stat-bars` flag or TOML option: the statistics without the bar graphs, tables and summary kept (phase B).

## Context, read from the code

**Paint is two things, and only one of them is drawing.**

- *The arithmetic.* `src/Apps/Paint/Transform.hh` (508 lines) does a page's numbers in a load-bearing order (`docs/stable/internals/paint.md` § A page): void, align the data, normalise, x range and gutter, y range and gutter, the ratio on the reference's bins (`rebinned`, `weighted`), and each curve's statistics (`Transform.hh:352-395`, `struct Statistics`, with the `measured` rows). `main.cc:278` writes them to `<PAGE>.stats.json`; `--ranges` writes `<PAGE>.ranges.json`, which also holds the legend's place for `auto` and `best`.
- *The drawing.* `Draw.hh` (1264 lines), `Font.hh`, and the RGBA PNG and Palatino PDF workarounds for ROOT.

**Everything else reads Paint's arithmetic, not its pictures.**

- mpl draws with Paint's ranges, voided bins and legend place (`framework/plot/mpl/backend.py:1-20`, `transforms.py:1-6`, `axis_limits` at `transforms.py:102`). mpl cannot draw a page Paint has not read.
- The statistics read Paint's `measured` rows: `framework/stats/bins.py:65-79` refuses a stats.json without them. `framework/runner/measure.py:3` runs `Paint --ranges-only` to get them.
- The plot stage refuses to start without `Paint.exe` (`plot.py:287-289`, `:318-320`), runs it in batches of `PAINT_BATCH = 200` pages (`plot_figures.py:75`, `plot.py:147-209`), and draws mpl afterwards from the same pages.

**ROOT also enters through the data, not only through Paint.**

- Each sweep is merged into `results/…/plots/root/<configuration>.root` by `App_yd2rt --merge` (`plot_data.py:132-160`), raw entries included, only so that Paint can read it.
- A data file is converted to ROOT for Paint (`plot_data.convert`, `plot.py:121`).
- mpl already reads the YODA itself (`backend.py:205` `_inputs`, `_heatmap` at `:423` with `yoda.read`).
- `overlay` takes a merged sweep's `.root` as input (`overlay.py:28` `_root_curves`; `docs/stable/guide/overlay.md`).

**The style already belongs to both, and carries ROOT's words.**

- `src/Apps/Paint/base.toml` is read by the runner (`plot_style.py:41-42`) and by mpl.
- Several of its keys are defined as ROOT's behaviour:
  - `ratio.divisions = 512` (ROOT's `NDIVISIONS` code, decoded in `backend.py:392-393`);
  - `axes.title_offset` (ROOT's offsets);
  - `axes.x.ticks` (ROOT's 1-2-5 step);
  - `output.font`'s "ROOT's Times, Helvetica, Courier";
  - the y range with no gutter (ROOT's `THistPainter` choice, emulated at `backend.py:579`);
  - a heat map's blank bins (COLZ, `backend.py:442`) and its ranges (`SetRangeUser`, `backend.py:476`).
- `markers.toml` has a `root` column.
- `[plot] backend` defaults to `"root"` (`framework/schema/run.toml:676-685`).

**What is tested through Paint.**

- `tests/integration/test_paint.py` (1330 lines, mostly `--dump-ranges` and `--dump-ratio` arithmetic).
- `test_paint_bins.py`, and `test_one_meaning.py` (one key, one meaning in both backends).
- `test_plot_stage.py` (54 mentions), `tests/runner/test_plot.py`, `test_plot_logs.py`.
- `tests/cxx/test_paint_scale.cc` and `test_paint_statistics.cc`.

These tests are the only written record of what the arithmetic must give, which makes them the parity oracle for the port.

**Claims re-checked.**

- `paint.md` says rebuilding Paint reruns nothing. That holds: Paint is not in any identity; the plot stage's stamp is the YODA's sha256 (`plot_data._cached`).
- The statistics stamp `statstable.code_hash()` hashes code files, so moving the arithmetic into Python recomputes every set's statistics once. That is expected, not a defect.
- `axes.grid` already exists (`base.toml`, `backend.py:555`), so item 5 is partly built.

## Target

```
YODA files ──► plot/engine (numpy) ──► PageNumbers ──┬─► plot/mpl draws (processes, one figure a layout)
                                                     └─► stats/ (measured bins, in memory or stats.json)
```

- **`framework/plot/engine/`.** Pure functions over numpy arrays, no matplotlib, no yoda objects past loading.
  - `load.py`: YODA to `Series(lo, hi, y, err, raw)` arrays, members for bands.
  - `page.py`: the six steps in paint.md's order.
  - `ratio.py`: `rebinned`, `weighted`, `safeDiv`.
  - `legend.py`: `auto` and `best`.
  - `stats.py`: `statistics` and `measured`.
  - Its output is one frozen `PageNumbers` per page; its JSON is today's `ranges.json` and `stats.json`, field for field, so stats/ and old Runs' files read alike.
- **`framework/plot/mpl/`.** The only drawer.
  - It reads `PageNumbers` and the style; it never mutates yoda objects (`transforms.py` goes into the engine).
  - Pages go to a process pool, each worker keeping one figure per layout and its fonts (this absorbs I-168's fixes for the pages).
- **The plot stage** calls the engine and mpl in-process. No subprocess, no `PAINT_BATCH`, no ROOT merge, no `fallback` path (G6's fallback existed only for a Paint failure).
- **The stats stage's `--ranges-only`** becomes the engine alone: no drawing, no subprocess.
- **The style** moves to `framework/plot/style/` (`base.toml`, `markers.toml` without `root`, `palettes.toml` already there). Each ROOT-defined key gets a matplotlib definition (Q4).

## How a step is written here

Each phase file lists its steps as `P<phase>.<n>`, each with **acceptance** (at most three bullets), its **check** (an exact command), the **files** it touches, the **seam** it is proven at, **blocked by**, and a **size** (XS–M; nothing larger). `PYT` below means `source gjallarhorn.sh && taskset -c 0-5 nice -n 10 python -m pytest -q`, run from the repo's root once `pgrep -af pytest` shows no other session's (invariants § Tests). New fast tests go in `tests/runner/` (the fast suite's `testpaths`), their goldens in `tests/golden/paint/`.

## Execution map

| Phase | File | What | Verified when | Blocked by | Size | Round |
|---|---|---|---|---|---|---|
| B | P6 § B, P4.1 (done) | `[stats] bars` and `--no-stat-bars`; the pool's workers by affinity | a set measured without bars has its tables, summary and no `bars/`; workers follow `taskset` | gate | S | 22, alone, first |
| P0 | (done) | Paint's answers recorded while Paint exists | goldens committed; the copy's hashes in scratch | gate | M | 23 |
| P1 | (done) | the numpy engine | every golden matched | P0 | L (8 steps) | 23 |
| P2 | (done) | mpl and stats on the engine; Paint off the path | fixtures' mpl pages byte-identical; the copy's statistics identical | P1 | L (7 steps) | 23 |
| ⏸ | — | the developer compares the copy, old against new | the developer's word | P2 | — | — |
| P3 | (done) | Paint, ROOT merges, the `root` backend deleted; docs | both suites; grep clean | ⏸ | L (8 steps) | 24 |
| P4 | [P4_mpl_native.md](P4_mpl_native.md) | ROOT-worded keys in matplotlib's terms; the pool | untouched pages byte-identical; touched ones read; times logged | P3 | L (7 steps) | 25 |
| P6 | [P6_statistics.md](P6_statistics.md) § A, C | the bars on the pool; items 11–12 | statistics identical; times logged | P4 | M | 26 |
| P5a–e | [P5_expansion.md](P5_expansion.md) | items 1–10, five groups | each group's checks | P4 | M each | 27–31 |
| P7 | [P7_catalogue.md](P7_catalogue.md) | the picks (Q18): C1–C9 (one round), R1, F1, F5 with H6 | per pick | P4 | M each | 32–35 |

**The frontier now:** P4 (round 25). B, P0–P3 were built in rounds 22–24 and closed 2026-12-01 (their record in [Notes](../../Notes.md)); their phase files left with them, in git at that close's parent.

**⏸ milestones:** after P2 (the developer compares a real Run's copy, old against new, before anything is deleted), and at P4's end (the pages a redefinition changed, read).

## Options

**Port, or redraw from scratch?** Port, then redefine.
- Recommended: P1–P2 change no pixel and no number, so any later difference is a choice made in P4 or goal 3, never a porting slip.
- Rewriting the arithmetic in mpl's idiom at once would mix the two, and the statistics (and so every ranking) could move unnoticed.

**Keep `stats.json` and `ranges.json` on disk, or in memory only?** Both.
- Recommended: in memory within a drawing, and still written beside each page. That keeps `heimdall rank`, old Runs and the summary reading what they read now, and the files remain the arithmetic's test surface.

**What of ROOT in the stack?** Asked as Q10, from `RootVmpl.md`.
- P3 deletes only what plotting uses: Paint, the plot stage's merges and conversions, the `root` backend. It does not touch App_yd2rt or ROOT in the stack.

## The gates' answers (2026-11-30)

Every question took its recommendation, except these four, in the developer's words:

| Q | Answer | What it changed |
|---|---|---|
| Q7 | `best` uses matplotlib's own `loc="best"` | P1.6 ports `auto` only; P2.2 draws `best` pages with matplotlib's and lists them (they leave the byte parity); P4.6 is empty; Q19 is moot |
| Q12 | several pads, each against a different reference (curves or data); the kinds (ratio, difference, pull) are welcome too | P5d.1: each pad has its own `reference`, `kind` defaulting to ratio |
| Q13 | "translation" is where an integer value's bin sits ([n, n+1), (n−1, n], [n−½, n+½)), a reading of the bin, not a statistical shift | P5a.4: drawing only, for integer axes; the per-source `x_shift` is dropped |
| Q14 | legend scaling is the legend's and its header's font sizes and spacing | P5b.2: `legend.scale` over `text.legend`, `text.header`, `legend.spacing`, `legend.header_gap`; no shrink-to-fit |

So, among the rest: Paint must be matched before it goes (Q1); fixtures and one real Run's copy (Q2); no ROOT merges, `.root` through uproot (Q3); old keys renamed with today's looks as defaults (Q4); `backend` retired, pages at `plots/<set>/` (Q5); the work dirs rewritten by script, dry run first (Q6); four formats (Q8); Pagella as TrueType (Q9, Q17); ROOT stays in the stack for Delphes, yd2rt and plotmerge (Q10); iminuit for fits, its download named at P5e (Q11); fills solid, hatched, outline and stacked (Q14); items 11–12 in csv, html and the PDF's top pages (Q15); the drawing rewritten, the metrics only if measured (Q16); catalogue picks C1–C9, R1, F1, F5, H6 (Q18); data's errors averaged while porting (Q20); `--no-stat-bars` drops the per-page bar images only, named `[stats] bars` and `--no-stat-bars` (Q21, Q22); B first as round 22, then P0–P4 before round 17 (Q23); goldens in git (Q24); workers by affinity, `[plot] workers` default 4 (Q25).

## Gate 1: the questions

Each has a recommendation; answer only where you disagree.

- **Q1 Parity gate.** Before deleting Paint, does the engine have to match Paint's answers: ranges to 1e-9 relative, statistics and ratios to 1e-12, mpl pages byte for byte? Recommend **yes**. The alternative is deleting Paint first and taking whatever moves.
- **Q2 The goldens' source.** Recommend **the fixtures and a copy of one real Run's pages** (as for I-168, in `forge/scratch/`). Only the fixtures' goldens are committed (`tests/plot/goldens/`). The real Run's stay in scratch, named nowhere.
- **Q3 Old Runs and `.root` inputs.** Recommend **no new ROOT merge**: pages read the members' YODA directly. An old Run's `plots/root/*.root` is ignored and left on disk, and `heimdall clean` may remove it. `overlay` keeps `.root` inputs (a TH1 or TGraph, or a merged sweep's folders) read through **uproot**, already in the stack (`recipes/settings.toml:35`), with no ROOT C++.
- **Q4 ROOT-defined keys.** Recommend **redefining in P4, with every default chosen so today's pages do not change** (P4.4's table):
  - `ratio.divisions` becomes `ratio.ticks = 12` and `ratio.minor = 5`.
  - `axes.title_offset` becomes `axes.title_pad` in points.
  - The no-gutter y range keeps ROOT's rule by default, with `axes.y.margin` as matplotlib's margins rule when asked.
  - A heat map keeps whole bins by default, with `heat.whole_bins = false` for exact ranges.
  - An old key is an ordinary unknown key (the house's rule), listed in `test_plot_tree.OLD_TO_NEW`.
- **Q5 `[plot] backend`.** Recommend **retiring the key**: one backend leaves nothing to choose. It becomes an unknown key, refused like any other: the house's rule for a retired form (`test_config.py:300` holds `backend yoda` already). Output goes to `plots/` with no `root/` or `mpl/` level. The alternative keeps the key, accepting only `"mpl"`.
- **Q6 Your work dirs.** If they set `backend = "root"` or a ROOT key, may a rewrite script (work.md § Rewriting a work dir, dry run first) change them at P3? Recommend **yes**. Writing into a work dir is ask-first.
- **Q7 The legend's `auto` and `best`.** Recommend **porting Paint's rules** (deterministic and tested) rather than matplotlib's `loc="best"`, whose overlap score can change between releases. `best`'s box size: Q19.
- **Q8 Formats.** Recommend **keeping pdf, png, svg and eps**. matplotlib writes all four, so Paint's EPS line-width rule, its two-pass RGBA PNG and the gs Palatino renaming all go.
- **Q9 Fonts.** Recommend **Palatino as TeX Gyre Pagella, through matplotlib's font manager and mathtext `custom` fonts**, embedded by matplotlib (Type 42). Without Pagella: a warning and DejaVu Serif, as today.

## Gate 2: goals 3–4

These depend little on gate 1, so they are asked now; any that do are marked.

- **Q10 ROOT's place.** Recommend: ROOT **stays in the stack** for Delphes, yd2rt and plotmerge, and leaves every drawing. An interactive HTML set through JSROOT stays an idea (I-number at close). The alternative makes ROOT optional in the recipes, built only when a toolkit has Delphes, yd2rt or plotmerge. That is round 19's business, and it saves hours of build where none of them is used.
- **Q11 Fitting's library.** Recommend **iminuit**, the HEP standard (Minuit2; least squares with errors; about 350 kB as a PyPI wheel, a download named at its round), for any model. Polynomials can be fitted by numpy alone and need no library. The alternative is scipy (`curve_fit`, about 35 MB); in the research, scipy's optimisers without gradients fail more often on these fits.
- **Q12 Several error pads (item 6).** Recommend **(a)**: a list of pads, each `{reference, curves, kind = ratio | difference | pull, range}`. (b), a pad per named error source of YODA 2, would come later as a `kind`. Which did you mean?
- **Q13 Integer bins (item 8).** Recommend **both**:
  - (a) the axis's drawing convention, which affects only the drawing;
  - (b) a per-source shift applied at load, which affects alignment, ratio and statistics, so that sources binned [n, n+1) and [n−½, n+½) can be compared.
  
  Was (b) the "bin translations" you meant?
- **Q14 Fill types (item 2).** Recommend solid, hatch patterns, outline-only and stacked. Is "legend scaling" one factor on the whole legend plus shrinking to fit, or something else, such as the legend's symbols matching the curves' widths?
- **Q15 Items 11–12, where they show.** Recommend a csv and the html summary for each. The PDF summary gets item 11's table and the top N pages of item 12 (N = 10), not every page. Item 12 on the page itself (each curve's rank in the legend) only when `legend.metric = "rank"` is asked for.
- **Q16 The statistics engine.** The profile says the arithmetic is under 1 % of the stats stage, and the bar graphs take 95 %. Recommend: **rewrite only the drawing** (P6 steps 1–3), and vectorise the metrics only if the new profile shows them above 5 %. The alternative rewrites the metrics and ranking as arrays anyway, for its own sake.
- **Q17 PDF fonts.** Recommend `pdf.fonttype = 42` (editable TrueType) in P4. It changes every PDF's bytes once, read by you; PNGs are unchanged.

- **Q18 The catalogue.** Which of P7's ideas join the plan? Recommend Canonical C1–C9, R1, F1, F5 and H6 first, a round each after P4. The rest stay in the catalogue to be picked later.

## Gate 3: found while fleshing out (2026-11-30)

- **Q19 `best`'s box.** *Moot: Q7's answer.* Paint's `bestLegend` sizes the legend by counting characters (`Draw.hh:680-700`), not by measuring text. Recommend: **P1 ports the estimate verbatim** (parity), **P4 replaces it with matplotlib's measured extent** (`Legend.get_window_extent`), listing the pages whose corner moves.
- **Q20 Data's asymmetric errors.** Paint averages a TGraph's low and high errors into one (`Draw.hh:71`), and every statistic uses that average. Recommend: **P1 keeps the average** (parity). The engine stores both, and C2 or a later round decides whether the statistics use them, which would move numbers on purpose.
- **Q21 `--no-stat-bars`'s reach.** Recommend: it skips **the per-page bar graphs only** (`statistics/<set>/bars/`, the matplotlib images: I-168's 317 of 334 s). The summary keeps its tables and the small bars inside its ranking tables (TeX, cheap), and declared `metric` figures still draw. A set measured without bars has its old `bars/` cleared, so no stale image is left.
- **Q22 Its names.** Recommend: `[stats] bars = true | false` (default true) in the TOML, and `--no-stat-bars` on every command whose stages include stats (`run`, `plot`, `stats`, as `--restat` and `--head-to-head` are), the flag beating the key for that job.
- **Q23 Where these rounds go.** The wrap-up's rounds 14–20 are open (`implementation/00_Index.md`), and round 17 (plot model) holds Paint work (I-162, I-185, I-195, I-200) that P3 makes void. Recommend: **B first (round 22), then rounds 23–25 (P0–P4) before round 17.** Round 17 is rewritten at its pickup, without its Paint items: I-162 closes as moot, I-185 and I-195 move to mpl only. Rounds 14–16 may run before or after; nothing here touches them.
- **Q25 Workers.** mpl's pool starts `os.cpu_count()` workers (`backend.py:87`), ignoring `taskset`'s affinity: a heavy drawing can use every core, against the invariant to go light. Recommend: **P4.1 counts the affinity's cores, capped by `[plot] workers` (default 4)**, and ships with B in round 22, since it is a fix.
- **Q24 Goldens in git.** Recommend **yes**: the fixtures' goldens (JSON, about 100 KB) in `tests/golden/paint/`, kept after Paint is gone. They are the only record of what Paint computed, and never regenerated (like `tests/reference/`). A change to them is ask-first.

**In one line:** the engine replaces Paint's arithmetic number for number, mpl becomes the only drawer, Paint and the ROOT merges go, then the twelve items and the picked ideas, a round each; `--no-stat-bars` and the worker fix go first, alone.
**Out of scope:** ROOT's removal from the stack (Q10: it stays for Delphes, yd2rt, plotmerge); any change to identities, seeds, App_Pythia, App_yd2rt, Rivet plugins or `tests/reference/`; 3-D, interactive web servers, mplhep; rewriting the metrics or ranking arithmetic unless A.4 measures a need.

**Assumptions** (correct any):
- Nothing rebuilds App_Pythia, App_yd2rt, a module program or a Rivet plugin. Nothing changes what an identity or seed hashes. `tests/reference/` is unchanged.
- Every set's statistics are recomputed once after P2 (the code hash changes), and must equal the old ones.
- numpy (already in the stack, 2.5.4) is the engine's one dependency. scipy is a goal-3 question (fitting).
- Rounds as the execution map numbers them (22 onward, after the wrap-up's 14–20, or before them: Q23).
- New dependencies only where a gate answer names them (iminuit); every download is named first.

## Decision log

- 2026-11-30: the research files are read after goals 1–2 are drafted (the developer's order). Done: P0–P4 written first, then `RootVmpl.md` whole and `Matplotlib.pdf`'s sections on styling, scales, legends, layout, publishing, production and performance.
- 2026-11-30: uproot is in the stack, so `overlay` keeps `.root` inputs without ROOT (Q3 revised).

## Not yet specified

- How the engine is parallelised: per page in the pool (simplest) or the whole set's arithmetic vectorised. Measured at P4 against I-168's profile.
- P5's keys' exact names and defaults: settled at each group's round, from gate 2's answers.
- P1: whether one page's curves are one 2-D array (vectorised) or a list of 1-D: measured at P1.8, chosen by its time on the copy. Either keeps parity.
- P7's steps: written for the ideas Q18 picks, at their pickup.
- P5e: whether expression models need more than arithmetic and numpy's functions (`exp`, `log`, `sqrt`, `erf`); `erf` would need a numpy-only implementation or iminuit's dependency set. Researched at P5e's pickup.

## Always / Never

- **Always:** the engine's order is paint.md's; one owner per number (the engine), with mpl and stats readers only; each page's numbers say how they were made (the method record).
- **Never:** a number moves in P0–P2; delete Paint before the ⏸ after P2; write a work dir without Q6's yes; name a real study.

## Progress

- 2026-11-30: goals 1–2 drafted (P0–P4); then the research read and goals 3–4 drafted (P5, P6). Gates 1 and 2 open.
- 2026-11-30: P7, a catalogue of ideas beyond the request, from the research; Q18 added.
- 2026-11-30: the gates answered (Q7, Q12, Q13, Q14 in the developer's words; the rest as recommended); P1, P2, P4, P5 changed accordingly.
- 2026-11-30: fleshed out to steps (every phase file); B (`--no-stat-bars`) added; gate 3 (Q19–Q24) from reading Paint's load and legend code, the stats stage and the open rounds.
- 2026-12-01: rounds 22–24 built (B, P0–P3), reviewed and closed; P0–P3's files deleted, § B of P6 done. Rounds 25–35 open.
