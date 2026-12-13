# Round 51 · Plot's input formats: `.yoda.h5`, CSV/TSV, HEPData, ROOT through `rt2yd`

Stage 3. Written 2026-12-08 from [design plan 25](../../design_plans/25_plot_formats/00_Plan.md), against `b07beab`. Ordered built by the developer on 2026-12-08 ("Make implementation plans and start implementing", with HEPData's submission format linked: <https://github.com/HEPData/hepdata-submission>).

## The gate

Design 25's answers, 2026-12-08: D1 one importer seam; D2 HEPData fetched by an explicit command, never in a drawing; D4 CSV/TSV bin edges required; D5 `rt2yd`, a chain tool on Heimdall's own uproot converter, shared with members and overlay; D6 a ROOT histogram's contents as they are, `divide_width` to divide.

**D3, taken again from the developer's link:** HEPData is read in its **submission format** (YAML: `submission.yaml` and its data files, a single-file submission, or the archive HEPData serves), parsed by Heimdall, not HEPData's YODA export. The fetch saves the record's YAML archive. Objects are named as HEPData's own YODA export names them, `d<table>-x01-y<column>`, its "Custom Rivet identifier" qualifier honoured. This also settles design 25's one unspecified item.

Planner's decisions (R), each the developer's to overturn:
- **R1 `.yoda.h5` needs no copy.** `yoda.read` opens it, so the engine reads it as it is; the runner's text inventory (`hepfiles.yoda_text`) gets its text through YODA, lazily, cached by path and mtime. Only formats YODA cannot read (CSV/TSV, HEPData, ROOT) are converted to a `.yoda` file.
- **R2 Converted files are built with YODA's Python** (`Estimate1D` with error sources, written by `yoda.writeYODA`), not hand-written text: the split `stat` part and asymmetric errors come out as the engine already reads them (`plot/engine/load.py` `_stat`).
- **R3 Where a conversion lives:** a member's in its Run's `inputs/` (as `assembled` already does for ROOT); a reference's in `<work>/.cache/datasets/<name>.<sha16>.yoda`; overlay's in its own work folder. Each stamped by its source's size and mtime.
- **R4 HEPData's record name** is the object path's analysis part: `/REF/<record>/d03-x01-y01`, `<record>` the file's name without its endings (`ins1116258v2`). A map value `hepdata:<record>/<id>` names `datasets/hepdata/<record>.zip` (or a folder of that name).
- **R5 The fetch writes a `datasets.toml` entry** (url pinned to the version, sha256), so `heimdall utils setup` fetches it again on another machine, through the code that already does (`setup.fetch_datasets`).
- **R6 `rt2yd`'s executable** is `{heimdall}/framework/bin/rt2yd`; its identity hashes it and `framework/runner/formats.py`, so a converter change reruns its points and nothing else's.

Assumptions standing:
- **No identity moves:** no existing tool folder changes; `rt2yd` is new.
- **Pages keep their bytes** for `.yoda`/`.yoda.gz` inputs: the seam changes no path a page reads today.
- **1D tables only** from CSV/TSV and HEPData; a 2D HEPData table is skipped and said. ROOT's TH2 becomes a 2D object (heat pages).
- **Other sessions may commit in this tree:** stage by named path; never `-a`.

## Found while planning (at `b07beab`)

- Endings are checked in nine places (`plot_data.py:100,252,264`, `overlay.py:27,93`, `cli_plot.py:38,490`, `cli_house.py:387`, `complete.py:88`, `cli_parse.py:249`, `plot_checks.py:398`): P1.2 makes `formats` their one owner.
- `hepfiles.root_curves` keeps `TH1*`/`TGraph*` by class name (`hepfiles.py:78`): a TProfile is skipped silently. P4.1.
- Reference files resolve in one function, `plot_data.data_source` (`plot_data.py:126`), called by plot pages, the stats measures, the report and plotdoc: P2.3's seam.
- `datasets.toml` and its fetcher exist (`setup.fetch_datasets`, `setup.py:331`): P3.3 reuses it.
- PyYAML 6.0.3 and uproot 5.7.7 are in the stack's Python; YODA 2.1.4 here reads and writes `.yoda.h5`.
- New work goes to a live doc, `docs/live/formats.md` (the docs were crystallised at `b64d9aa`).

## Phases

| Phase | What | Check | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_seam_h5.md) | `formats`, the one table of endings; `.yoda.h5` everywhere | test_formats, the plot and overlay tests | — | M |
| [P2](P2_tables.md) | CSV/TSV: the parser, as reference, member and overlay | test_formats, plot data tests | P1 | M |
| [P3](P3_hepdata.md) | HEPData: the parser, `hepdata:` values, `heimdall utils hepdata` | test_formats, a real record (⏸ the download) | P2 | M |
| [P4](P4_rt2yd.md) | ROOT: TProfile and TH2 in the converter; the `rt2yd` tool | test_formats, the tool's tests | P1 | M |
| [P5](P5_close.md) | docs, the suites, hand-over | test_docs, fast, slow | P1–P4 | S |

Milestones (written in Progress; no pause but ⏸): **P3.4 ⏸** a real record's download is asked (file, source, size) before fetching.

## How a step is done

Read the step's files; write the test first and see it fail on the old code; change the code; run the step's named check (`set +u; source gjallarhorn.sh; taskset -c 0-5 nice -n 10 python -m pytest -q <tests>`); update the live doc; commit the step by named paths, one concern a commit, `(round 51 P<n>.<m>)` in the message. Log the step in its phase file.

**Stop rule:** a check failing outside the step's scope goes to `Implementation_Issues.md` with its output; the step is `blocked` if it depends on it, and the work goes on.

## Always / Never

- Always: one table of endings (`formats.ENDINGS`); a converter's import lazy, inside its function; conversions cached and stamped; tests write only `forge/scratch/`.
- Never: a network fetch in a drawing or a test; a format guessed from content; a change to an existing tool folder, `identity`, or `tests/reference/`; a real work dir named in a test.

## Decision log

- 2026-12-08: D3 taken again as the submission format (the developer's link); R1–R6 by the planner.

## Ledger (design 25)

| Item | Home |
|---|---|
| The design: one importer seam | P1.1, P1.2 |
| P1 `.yoda.h5` | P1.3, P1.4 |
| P2 CSV/TSV (D4) | P2.1–P2.4 |
| P3 HEPData (D2, D3) | P3.1–P3.4 |
| P4 ROOT (D5, D6) | P4.1–P4.3 |
| P5 docs | P5.1 |
| Not yet specified: HEPData's naming | settled by D3 (above) |
| Assumptions (reading only; 1D; Scatter2D-like; `datasets/hepdata/`) | stand; R2 makes converted objects Estimate1D, which the engine reads like data |

## Progress
- **P1 done:** `6ad019f` (P1.1 formats), `c8925eb` (P1.2 every ending check), `d978e3a` (P1.3, P1.4 `.yoda.h5`); found and fixed on the way `a680b65` (round 50's stale `set_cells` call in `--plan`'s totality count). Targeted: 729 passed. I1 filed (a line-style test failing before the round).
- **Paused after P1** (2026-12-08, the developer's word: design 26's D6): round 52 (the views' layout) runs first; P2 resumes after it.
- **P2 done** (resumed 2026-12-08 after round 53): `011bb8a` P2.1, `0df363c` P2.2, `e5525d0` P2.3, `2211f9b` P2.4 (with P1's overlay bug: its `formats` parameter hid the module, so every overlay raised).
- **P3.1–P3.3 done:** `09a456f`, `c8a76d4`, `745614f`. HEPData serves a `.tar.gz` (`HEPData-ins<N>-v<V>-yaml.tar.gz`), not the plan's `.zip`: kept with the served ending.
- **P3.4 done** (ZEUS ins1116258, the developer's yes; YAML 4971 B, YODA export 3110 B, both by curl into `forge/scratch/round51/hepdata/`): our 12 objects and the export's 12 agree in edges, values, every error and the sources' labels (`stat`, `sys,JEscale`, `sys,uncorr`); nothing skipped. Only the analysis part differs: ours `/REF/ins1116258v1/dNN-x01-y01` (R4), the export's `/REF/ZEUS_2012_I1116258/dNN-x01-y01` (HEPData's own record metadata names the Rivet analysis; the YAML archive does not). See I2, I3.
- **P4 done:** `8bc1272` P4.1 (ROOT classes → YODA), `98889dc` P4.2 (the `rt2yd` tool, 3 tests). **P5.1 done:** `cd0c328` (docs/live/formats.md, MAP). test_docs: 657 passed, I4 failing.
- **Open:** P5.2 the suites (run once with rounds 52 and 53, after round 52), P5.3 hand-over at that point. For the developer: I1–I4.
- **P5.2 done** by round 52's suites of 2026-12-09 (fast 7 failed, all I1 and I4; slow 173 passed) and again at `1c884bdf`: **Suites at `1c884bdf`** (2026-12-13, alone, light; one run for every open round): fast 8 failed, 5108 passed, 7 skipped, 24:51 (`~/Himinbjorg/forge/logs/suite-fast-1c884bdf.log`); slow 173 passed, 17:45 (`suite-slow-1c884bdf.log`). The 8 were all failing before: `test_palettes` ×4, `test_mpl_drawing`'s twelve colours, `test_plot`'s mkhtml line styles (I-207's palettes), `test_docs`' tool-folder page (round 51's rt2yd, I4), `test_runs`' date-pinned lost run (round 56's note: it ages out).
- **P5.3:** I1 and I4 stay open (Implementation_Issues), I2 and I3 for the developer. **Round 51 done; waiting for review.**
