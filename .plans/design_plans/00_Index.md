# Design plans from the audit of `Prompt.md`: index

Written 2026-11-14. **Stage 2 (design plan, for the developer)** of [work](../../docs/rules/work.md). Source: [the audit](../Audit/00_Index.md) (stage 1) with the developer's answers of 2026-11-13. No code is changed and nothing is committed. The next stage is an implementation round per folder, once the developer approves that folder.

**Where this is.** `.plans/design_plans/`, as `work.md` now says (G0, 2026-11-14).

**Approval:** given 2026-11-14, for every folder, at the implementation rounds' gate. Their order, which moves 09 before 11 and splits 11 around 12, is [the rounds' index](../implementation/00_Index.md).

## How it was checked

This machine is the lab PC. It has Himinbjorg, the stack and a real study's work dir. The audit said its machine had none of these, so its "cannot be done here" items can be done here now (item 6's profile, 5g's read of the rendered pages).

Every load-bearing claim of the audit was read again in the code. Where this plan cites `file:line`, the line was opened today. Probes that were run (each one read-only, or writing to the scratchpad):

| Probe | Result |
|---|---|
| `heimdall where`, `heimdall runs`, warm, three times each | 197–301 ms per call; a bare `python3 -c pass` takes 16 ms |
| `python -X importtime framework/bin/run where` | `runner.cli` takes 87 ms cumulative. Of that, `runner.cluster` is 45 ms and `runner.setup` is 9 ms (it pulls in `urllib.request` and `http.client`) |
| The identity parts of a points-library entry in a real study's work dir | `tools[0].argv[2] = {work}/configs/<A>/<card>`: the Assignment's path is in the key |
| The `energies` quantity in a real study's shared config | each value is a list, `[E_e, E_p]` (e.g. `[18, 275]`); the tag is `"18x275"` |
| `command -v pdflatex` | `/usr/bin/pdflatex`: the system's TeX, not the stack's |

## Corrections to the audit

Found while checking. Each one changes a design below.

| # | The audit said | The code says | Changes |
|---|---|---|---|
| C1 | `plot --no-stats` deletes the old numbers unless the clearing step changes (02 §2b, its third "matters most") | **Wrong.** `statistics/<set>/` is cleared only inside `_tables` (`plot.py:1906`), which runs only `if table` (`plot.py:2037`), and `table = bool(stats)` (`plot.py:1698`). A drawing that measures nothing already leaves the numbers alone | 2b is a flag and a sentence, size XS–S. Q1.1's "the draw step must stop clearing" holds already |
| C2 | `entry_of` guesses index against id tail when the number is past the live list (02 §2e) | Worse. A third fallback takes **any substring** of an id (`cli.py:2309-2310`). Ids start with the date, so `heimdall runs --forget 1114` forgets the one run whose id contains `1114`, if exactly one does | 2e gains a severity: a destructive option (`--forget`) can act on a guessed run. It is the first round |
| C3 | Whether two Assignments share a library key is unknown; probe it (01 §1d) | **Answered.** A tool's `argv` holds `{work}/configs/<A>/<card>`, so the same card in two Assignments gives two keys. Builds on two machines give two `exe` hashes | Merging two Assignments' libraries (1d a) pools nothing. Importing (1d b) pools only from another work dir on this machine, with the same Assignment name |
| C4 | A derived axis is cut from a quantity's tag by a regex (Q3.2, answered "as recommended") | A real study's `energies` values are lists, `[E_e, E_p]` | An index into the value (`part = 0`) is simpler: it needs no regex in TOML, and its values are numbers, so the pages sort 5, 9, 10, 18 and not as strings. Asked again as G3 |
| C5 | The summary set by LaTeX means `paper.py` goes (Q5.1) | `typeset.document` already typesets the summary's model for the report (`report.py:1522`). `paper.py` also owns the model's helpers: `shown`, `reach`, `colour_of`, `note_numbers` and the item classes, which `webpage.py` and `typeset.py` read | Q5.1 mostly reuses existing code. Those helpers move to a module of their own, and only the A4 layout engine (about 550 of 750 lines) is deleted |
| C6 | Whether mpl can draw a page with no Paint is unknown (05 §5h) | **Answered.** mpl reads Paint's ranges file: `page.ranges["voided"]`, `["x"]`, `["data_bins"]` (`mpl/backend.py:157, 205, 213`) | mpl cannot draw a page that Paint never read. The fallback is narrowed (G6) |
| C7 | The daemon's saving is unmeasured (07) | It is measured now: a trivial call takes 200–300 ms, of which imports are about 100 ms | This is below the audit's own bar of 300 ms. Lazy imports save about half the import time with no second process |
| C8 | (not covered) | `pdflatex` is the system's (`/usr/bin`) | Once the summary needs LaTeX, a machine without TeX must still get the HTML summary (G5) |

## The vetting, item by item

Each item is judged on how useful it is, what the user meets, and its cost in code against the convenience it gives. "Build" means a design plan in its folder. "Narrowed" means built smaller than asked, with the reason given.

| Item | Useful | What the user meets | Cost (code) | Verdict |
|---|---|---|---|---|
| 2e run references | high: removes a guess that can forget the wrong run | one rule, read from the form alone; `watch 2` works | S | **Build first** · [01](01_run_references/00_Plan.md) |
| 10 `queued-to` in a file | medium | one key; refused when it names no live run | S | **Build** with 2e · [01](01_run_references/00_Plan.md) |
| 5e polarity, Target Zero | high: today a score is wrong (alternating pulls score as perfect) | headers say which way is better | XS–S | **Build** · [02](02_scoring/00_Plan.md) |
| 5c `trim_min`, key-metrics table | medium | small sweeps no longer show a "trimmed mean" of one value | XS + S | **Build** · [02](02_scoring/00_Plan.md) |
| 2b `plot --no-stats` | high, cheap (C1) | a fast redraw | XS | **Build** · [03](03_plot_command/00_Plan.md) |
| 2a labelled blocks, live counters | medium-high on long drawings | a section a stage, a row a step, in the watch view's own layout; a block a stage when piped | M | **Build**, as events (one stream for the terminal and `watch`) · [03](03_plot_command/00_Plan.md) |
| 2d plot as a job, stage `plotting` | medium | `d` detaches a drawing; `runs` lists it | L | **Build**, after a lock per Run's results, which is needed anyway · [03](03_plot_command/00_Plan.md) |
| 2c `[plot] make_report` | medium | a run or a drawing ends in its report | S | **Build** last in its folder · [03](03_plot_command/00_Plan.md) |
| 6 profile, skip when unchanged | high if the time is in Python, nil if it is in Paint | faster redraws | profile: no code; skip: S; store: decided after the profile | **Build the profile and the skip**; the store waits · [04](04_stats_efficiency/00_Plan.md) |
| 5b/5d/5i summary in LaTeX, density | high: display maths, a linked contents, density, and about 550 lines deleted | a better summary; pdflatex is needed for its PDF | M–L | **Build** after 04's profile · [05](05_documents/00_Plan.md) |
| 5a/5f wording, method sections | high for reading | plain headers, every term defined | S–M (strings) | **Build** · [05](05_documents/00_Plan.md) |
| 5g report rendering bugs | high | fewer broken pages | M, unknown until read | **Build**: the read can happen here now · [05](05_documents/00_Plan.md) |
| 5h mpl fallback | low: Paint rarely fails on one page | a missing figure is named, with why | M for little (C6) | **Narrowed** (G6) · [05](05_documents/00_Plan.md) |
| 3a derived axes, `where`, `pages` list | high: a real study writes six sets where one would do | one set of about ten lines | M | **Build**, by `part` (G3) · [06](06_sets_paging/00_Plan.md) |
| 3b short figures stay inline | low-medium | a document as compact as its config | XS | **Build** · [06](06_sets_paging/00_Plan.md) |
| 3c other paging ideas | unknown | — | — | **No**: none in this round (Q3.5) |
| 4b/9 fills, alphas | high for physics pages | fills to zero, to the axis and between curves; one alpha in both backends | M–L | **Build**, split into fill and alpha, then fill-between · [07](07_labels_fills/00_Plan.md) |
| 4a seven title slots | medium | every config's `title` is migrated to `titles.top_center` | M | **Build** as decided; the churn is said in its plan · [07](07_labels_fills/00_Plan.md) |
| 1a presets | medium: the defaults become TOML that can be read, and `presets = false` gives a bare document | nothing changes unless a config asks | M | **Build**, as an implicit import (no new merge code) · [08](08_config_defaults/00_Plan.md) |
| 1c `errand.name` from the configuration | low-medium | one key fewer in a file whose configurations name their errand | S–M | **Build**, narrowed to "every configuration agrees" for errand-level outputs · [08](08_config_defaults/00_Plan.md) |
| 1b `library = true` by default | high for new studies | a copied Run folder needs `cp -rL`; `--rerun` reaches other Runs | S code, M tests | **Build** with the own-folder rule (Q1.4) · [09](09_points_library/00_Plan.md) |
| 1d library merge and import | low (C3) | — | M | **Park** as an `idea` issue with C3's evidence (G7) · [09](09_points_library/00_Plan.md) |
| 7 daemon | negative on the numbers (C7) | a process the user did not ask for | L, plus a second code path | **No**. Lazy imports instead · [10](10_daemon/00_Plan.md) |
| 8 command forms | — | — | — | **Out**: I-160, the developer's word (Q8.1) |

## The folders, in the recommended order

The order is: correctness first, then what unblocks other work, then the developer's daily convenience. Each folder is one implementation round, unless its plan splits it.

| # | Folder | Holds | Waits on | Size |
|---|---|---|---|---|
| 01 | [run_references](01_run_references/00_Plan.md) | 2e, 10 | nothing | S–M |
| 02 | [scoring](02_scoring/00_Plan.md) | 5e, 5c | nothing | S |
| 03 | [plot_command](03_plot_command/00_Plan.md) | 2b, 2a, 2d, 2c | 01 (its run references) | L: two rounds |
| 04 | [stats_efficiency](04_stats_efficiency/00_Plan.md) | 6: profile, skip, store | nothing; before 05 | profile + S |
| 05 | [documents](05_documents/00_Plan.md) | 5b, 5d, 5i, 5a, 5f, 5g, 5h | 02 (headers), 04 (the profile) | L: two rounds |
| 06 | [sets_paging](06_sets_paging/00_Plan.md) | 3a, 3b | G3 | M |
| 07 | [labels_fills](07_labels_fills/00_Plan.md) | 4a, 4b, 9 | nothing | M–L |
| 08 | [config_defaults](08_config_defaults/00_Plan.md) | 1a, 1c | 05 (the report recipe moves into the preset) | M |
| 09 | [points_library](09_points_library/00_Plan.md) | 1b; 1d parked | nothing | S–M |
| 10 | [daemon](10_daemon/00_Plan.md) | 7: verdict, lazy imports | nothing | XS |
| 11 | [auto_serial](11_auto_serial/00_Plan.md) | the developer's, 2026-11-14, not in the audit: a Run is matched by its baseline (what the tools are given, without the swept quantities); `serial.auto_mode`; readers take the matching Run; `results.load` finds nothing today | nothing; recommended after 02, before 03 | M |
| 12 | [phases](12_phases/00_Plan.md) | the developer's, 2026-11-14: configuration (vet, plan, choose the Run, ask, write records and the entry) in the command typed, then execution in the run's worker; a 480-point configuration plans in 24.6 s today, 22.6 s of it card checks | 11's P1–P2; before 11's P3a and 03's P5 | M–L |

11 was added after the audit; its questions, S1–S18, were answered on 2026-11-14 ([its plan](11_auto_serial/00_Plan.md)). 12 came from S17–S18; its questions, P1–P6, were answered on 2026-11-14 ([its plan](12_phases/00_Plan.md)).

06 and 07 do not depend on 01–05. If the developer wants daily convenience first, 06 and 07 can run before 03 (G1).

## The gate: new questions only

**Answered 2026-11-14:** every recommendation accepted, except G4 and G12, changed as their rows say. G2 was finalised earlier the same day.

The developer answered 43 questions on 2026-11-13. These are only what today's check raised, or what the audit left to confirm. Each is worded so that **yes accepts the recommendation**.

| Id | Question | Recommended |
|---|---|---|
| G0 | Design plans live in `.plans/design_plans/`, and `work.md`'s table gains that line? (The audit's `.plans/Audit/` is renamed to `.plans/audits/prompt/` at the close) | Yes (2026-11-14) |
| G1 | The order above: correctness (01, 02) before convenience (06, 07)? | Yes (2026-11-14) |
| G2 | **Finalised 2026-11-14** ([03 Functional §6](03_plot_command/Functional.md)): the state `running` is renamed `live`, never shown; a live run's stage, `running`, `plotting` or `reporting`, is shown and typed; `--state live` lists all three; a stage's blocks are steps | Settled |
| G3 | A derived axis takes a part of a list value, `part = 0`, in place of a regex over the tag (C4). A regex form (`match`) is added later, and only if a quantity whose value is not a list needs it? | Yes (2026-11-14) |
| G4 | **Changed:** the current list shows a `heimdall plot` job while it goes; a run's plot stage is its run's. A finished plot job is left out of the history lists (`--5` … `--month`) unless `--plots` is given | Settled |
| G5 | Without `pdflatex` the summary is written as HTML alone, and one line says why there is no PDF? | Yes (2026-11-14) |
| G6 | 5h narrowed: a page Paint read but failed to draw falls back to mpl; a page that has no ranges file is named on the front page with why, and is not drawn? | Yes (2026-11-14) |
| G7 | 1d parked: one `idea` issue holding C3's evidence; nothing is built until a case that pools is shown? | Yes (2026-11-14) |
| G8 | With `library = true` the default, `--plan` and a run's start line name the other Runs that a `--rerun` of a pooled point changes, and nothing is refused? | Yes (2026-11-14) |
| G9 | A Run's plot document names its presets, and a redraw reads the presets as they are now, as code defaults are read today. The record's snapshot keeps a copy for `reproduce`? | Yes (2026-11-14) |
| G10 | Two drawings of one Run: the second is refused, naming the first (`heimdall watch <N>`), rather than waiting? | Yes (2026-11-14) |
| G11 | The derived axes' table is `[plot.derived]`, not `[plot.axes]`: a plot document already has `[axes]`, meaning the swept quantities (`plotdoc.py:442, 514`), and one word should not name two things in one file (the class of I-153)? | Yes (2026-11-14) |
| G12 | **Changed:** the report preset lists the default sections themselves, as `[[report.section]]` tables, in place of a `default_sections` switch. Two recipe features make that possible: `set = "*"` repeats a section once a set drawn, and a `stats` section with no `set` takes the first set measured ([08](08_config_defaults/00_Plan.md)) | Settled |

**Assumptions I am making; correct me now or they stand:**
1. Every 2026-11-13 answer in the audit stands as written, except where G2–G10 refine it.
2. No folder changes what an identity or a seed hashes. 09 changes where a point lives, not its key. Nothing here rebuilds `App_Pythia` or a module. Paint is rebuilt in 07, which is plot-only and safe.
3. Nothing writes into a work dir. Probes copy a Run into `forge/scratch/` first.
4. Fixture outputs stay byte for byte, except where a step names a change of look (07's alpha commit, 05's renderer) or of numbers (02's polarity).
5. Each folder's live doc is written in the commit that changes what a reader may rely on.

**Out of scope:** item 8 (I-160), the daemon itself, 3c's other paging ideas, a statistics database before 04's profile, library merging (G7), a work-dir-wide library (I-146), `heimdall plot --queued-to` (Q2.4, an issue).

## The ledger

Every item of the audit, and where it went. At the close each closed file of `Audit/` is deleted.

| Audit file | Items | Homed in |
|---|---|---|
| 01 | 1a · 1b · 1c · 1d | 08 · 09 · 08 · 09, parked (G7) |
| 02 | 2a · 2b · 2c · 2d · 2e | 03 · 03 · 03 · 03 · 01 |
| 03 | 3a · 3b · 3c | 06 · 06 · closed (Q3.5) |
| 04 | 4a · 4b | 07 · 07 |
| 05 | 5a · 5b · 5c · 5d · 5e · 5f · 5g · 5h · 5i | 05 · 05 · 02 · 05 · 02 · 05 · 05 · 05 (G6) · 05 |
| 06 | the profile, the store | 04 |
| 07 | the daemon | 10 |
| 08 | command forms | I-160 (out) |
| 09 | fills | 07 |
| 10 | `queued-to` | 01 |

Issues to write at the close (from the audit, kept): `heimdall plot --queued-to` (Q2.4); marginals by a derived axis (Q3.3); queueing as a policy (item 10); lazy imports (10); library merging (G7).
