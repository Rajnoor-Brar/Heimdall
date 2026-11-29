# Review C: verdict (rounds 08, 09)

Stage 4, by a session that implemented neither round. Reviewed at `462284b`, 2026-11-29. No code has changed since review A's `8e43556` (`git diff --stat 8e43556 HEAD -- framework src tests gjallarhorn.sh Makefile` is empty). Brief: [C_plotting.md](C_plotting.md).

**Verdict: not sound.** One defect is proven at medium grade and four at low. None loses data. The five claims hold where they were probed: every look key is drawn by both backends; the tree's paths and the readers agree; round 09's map draws the same at the reader; the colour grammar is one. The one defect left in the rewrite's backups is `--verify`'s record, not a backup.

## The commit map

| Round | Commits |
|---|---|
| 08 mpl backend | `0b39f5e` P1.1 · `dd82868` P1.2 · `8c861e3` P1.3 · `fb038c0` P1.4 · `421616b` P1.5 · `c9118f3`, `13259a0`, `8cec79e` P1.5's eye (auto legend, ratio title, padding) · `ce462c3` P2.1 · `688b180` P2.2, P2.3 · `f51fc1f` P2.4 · `100360d` P2.5 · `0ed2f41` P2.6 · `d55ed48` P3.1 · `e73dd07` P3.2 · `703c6ae` P3.3 · `b3be88a` (the plot stage's tests leave the report out) · `1779e34` P4.1, P4.2 · `e509c2a` P4.3 · `0924450` P6.1 |
| 09 plot tree | `886b383` P2 · `b3f663a` P3 · `b9ace3b` P4.2's doc · `68b68f4` P4.2's test fix |

**A contradiction in the brief:** it lists `1c3abf7` under round 09. That commit is round 10's P2.1 (the word table), as review A's map has it and as its own subject says. Its one round-09 touch is two docs lines that name round 09's paths. It is reviewed in A.

How each was read:
- in full: `forge/rewrites/09/rewrite.py`, `src/Apps/Paint/Style.hh`, `src/Apps/Paint/base.toml`, `framework/runner/plot_style.py`'s style half, `tests/integration/test_one_meaning.py`, `tests/runner/test_plot_tree.py`'s checks;
- by behaviour at `HEAD`: every other commit, through each claim below. The diffs were not read line by line, except `886b383`'s `report.py` hunk.

## The suites

Review A's counts at `8e43556`, which this `HEAD` shares: `tests/runner -m 'not slow'` 2908 passed, 11 skipped; `tests/integration -m 'not slow'` 206 passed; `-m slow` 182 passed. The slow 182 include `test_one_meaning.py`'s 112.

Run here, alone, under `taskset -c 0-5 nice -n 10`, with the stack loaded (`pgrep -af pytest` empty before each):

| Tests | Result | Time |
|---|---|---|
| `tests/runner/test_plot_tree.py test_key_spelling.py test_palettes.py test_plot.py test_sweeps.py` | 402 passed | 1 m 37 s |
| `-m slow tests/integration/test_one_meaning.py` | 112 passed | 1 m 48 s |

**What else ran:** a user's sweep in a real study's work dir, about 24 Rivet processes; load 49 → 18 over the review; swap full, about 6 GB available. No other pytest ran. Probes ran in `~/Himinbjorg/forge/scratch/reviewC/`: a copy of review A's built fixture (`built/`, its `env.sh` pointed at the copy), the pre-09 fixtures (`rw/`, `wd/`), `old/` (`git archive 886b383^ framework`), `edge/`, `fake/` and `stats/`.

## Claim 1: every look key is drawn by both backends · holds

- `test_one_meaning.py` draws one page per `base.toml` leaf in each backend, as `base.toml` has it and with the key changed, and asserts the PNGs differ. Its `UNREAD` table is empty, so no key is refused by either backend. `test_every_key_has_a_changed_row` holds `CHANGED` to `base.toml`'s 55 leaves. It ran: 112 passed.
- Read against the code:
  - Paint's `readStyle` names every leaf, and nothing else (`Style.hh:205-320`, by a scan of its path strings).
  - mpl names the rest through its tables: `page["margins"]`, `yb.ratio_window(…, page.style["ratio"])` for `ratio.range` and `ratio.limits`, `style["axes"][axis]["scale"]`.
- **Unproven:** the test proves that a key *changes* both drawings, not that it changes them alike. It also builds the page document by hand, past the runner's `[plot]` → document wiring (claim 2 covers that).

## Claim 2: the tree's paths and the readers agree · holds

- `schema.style_keys()` equals `base.toml`'s leaves. `STYLE_CHOICES` and `STYLE_RANGES` name only leaves.
- No table of the tree has a key that is both a runner key (schema) and a look key (`base.toml`). Per table, the runner's keys are:
  - `output`: `formats`;
  - `curves`: `band`, `between`, `min_entries`, `normalise`, `void_empty`;
  - `data`: `file`, `legend`, `map`, `use`;
  - `axes`: `auto_range`, `range_pad`;
  - `legend`: `header`, `metric`;
  - `ratio`: `show`.
- A misspelt look key is refused wherever it is written: `[plot.curves] widht`, `[plot.axes] tick_lenght`, a figure's `[plot.figures.f.axes.y] sclae`, and a set's `axes = { x = { sclae = … } }`. `heimdall check` printed "unknown key" for each. `look_of`'s silent skip of non-`base.toml` keys (`plot_style.py:310`) is therefore safe.
- A set's tree keys reach its pages. `set_entries` with `axes.x.range`, `axes.y.gutter`, `legend.header` and `ratio.show` gives `page_settings` exactly those. `look_of(spec.keys)` gives the set's `axes.x.scale`, `legend.position` and `ratio.gap`.
- The preset `heimdall:root` passes `check_style` in the tree.

## Claim 3: round 09's rewrite maps each old key to the path that draws the same · holds at the reader; the drawing comparison not made

- **The fixtures.** `rewrite.py --files` on copies of the ten pre-09 fixture errand files (`git archive 886b383^ tests/fixtures/work`) wrote all ten. Each parses identical to the round's own fixtures at `886b383`.
- **The readers.** One `[plot]` and one figure set every moved key to a value other than its default: the page keys and a style of 22 look keys, inline and nested. That covers `ratio` beside `style.ratio.*`, `axes.scale.{x,y,z}`, `axes.ticks.*`, `page.*` and a figure's `x_label`, `y_label` and `style`.
  - Old code (`886b383^`'s `plot.page_settings` and `plot.style_of`) read the old table.
  - New code (`plot_checks.page_settings`, `plot_style.style_of(look_of(…))`) read the table `rewrite.migrate` made of it.
  - Paint's `[page]` and the merged `[style]`, the figure's included, are identical once the old style's names are mapped by `STYLE_MAP`.
- **Edge cases**, all written as expected and parsing as `migrate` makes them:
  - `[plot] ratio = true` with `[plot.style] ratio.range` and an inline `legend = { … }`;
  - a `#` inside a string, `[plot.style.axes.scale]` as a header;
  - a figure's inline `style = { ratio = { … }, axes = { scale = { … } } }` beside `ratio = false`;
  - `[[plot.sets]]` with `x_range` and `y_gutter`, and `[plot.sets.named]` with `legend_header`;
  - dotted `style.page.dpi` in `[plot]`;
  - a `[[report.section]]`'s `plot = { …, style = { page = … } }`.

  A set's `band` was listed "by hand", by design.
- **Not done: PNGs byte for byte against the old code.** Round 08 and 09's Paint (before `886b383`) is not on disk, and today's Paint refuses the old `[style]` paths, so neither old backend can draw. Building the old Paint into scratch was weighed and not done: ROOT's compiler takes about 3 GB, and the machine had about 6 GB free with swap full under a real study's sweep. The reader-level identity above is the evidence. Both backends draw from those two tables alone.

## Claim 4: one colour grammar · holds

- The forms `#aabbcc`, `#AABBCC`, `#aabbcc80`, `#abc`, `red`, `kRed`, `2`, `#aabbccd`, `none`, ` #aabbcc` and `#aabbcc\n` were fed to five entry points:
  - `output.background`, `data.colour` and `curves.palette` (`check_style`);
  - a curve look's `colour` and `fill_colour` (`check_curve_style`, which `curves.between` and `[plot.looks]` also call).

  All five accept the first three and refuse the rest alike, except `none`, which only `output.background` takes, as `base.toml` says.
- Paint's `rgba` (`Draw.hh:91-99`) and its background check (`Style.hh:233-236`) take the same two forms. `palettes.load` refuses others in `palettes.toml`.

## Claim 5: the rewrite's seam never shares a path with a real backup · holds for the backups; one record still shared in kind

- A seam (`--work`) backs up into `forge/scratch/09/seam-backups/`, and the real write into `forge/backups/09/` (`rewrite.py:494`). A real write refuses when its work dir's `.tgz` exists (`:495-496`). The dry run's record and report are `seam-before-<n>.json` and `seam-report.txt` for a seam, and `before-<n>.json` and `report.txt` for a real run (`:452`).
- I-182's backups and report are gone, deliberately: Issues.md records their deletion under G19.

### C4 · low · A second dry run empties `--verify`'s record, which then passes on nothing
- **Where:** `rewrite.py:452`. Each `--dry-run` rewrites `before-<n>.json` with the files that still hold old keys, and `--verify` checks only those.
- **Proof:** on a copy of the pre-09 fixture (`reviewC/wd`), using a copy of the script under `reviewC/fake/`, so the checkout's `forge/` was not written:
  - `--dry-run` → "10 file(s)";
  - the write;
  - `--verify` → "checked (10 file(s))";
  - `--dry-run` again → "0 file(s)";
  - `--verify` → "checked (0 file(s))", exit 0.

  A dry run taken to look after the write silently voids the check. This is I-182's seam again: a later run overwriting an earlier one's record.
- **Overlaps:** I-183 ("a seam never shares a path with a real backup"), I-182.

### C5 · low · `rewrite.py --files` writes in place with no backup and no check for a live run
- **Where:** `rewrite.py:439-450`. The `--files` branch writes each file. It makes no `.tgz` and reads no `heimdall runs`.
- **Proof:** the fixture and edge runs above wrote their files, and no backup appeared anywhere. I-180's "Done when" names `forge/rewrites/09/rewrite.py --files …` for work dir 2's files. That work dir is a git repository, which lessens the risk.
- **Overlaps:** I-180, I-183.

## Proven defects elsewhere in the rounds' files

### C1 · medium · The "curves look alike" note tells a set to take a key a set refuses
- **Where:** `sweep_sets.py:750-752`. When a set's curves share a look, the note ends `give them … the set a longer palette, style = { curves = { palette = ["#rrggbb", …] } }`. After round 09 a set has no `style`, and its `curves` is its curve filter.
- **Proof:** in `set_entries`:
  - `{"name": "s", "points": [1], "style": {"curves": {"palette": […]}}}` is refused: "a set takes no 'style'";
  - `curves = { palette = […] }` is taken as a filter of a quantity named `palette`.

  The working form is a figure with `sets = ["<set>"]` and `[plot.figures.<f>.curves] palette`, as `plots-sets.md:43` says. `tests/runner/test_sweeps.py:257-258, 311-312` pin the stale text word for word.
- **Overlaps:** none. Round 09's "a set's `curves` stays its curve filter" (P2's log) moved the hint `_tree_hint` but not this note.

### C2 · low · `heimdall explain`'s own example is a key it refuses
- **Where:** `cli_parse.py:242`: `help="e.g. plot.y_gutter, …"`, and so the generated `docs/reference/commands.md:130`.
- **Proof:** `heimdall explain plot.y_gutter` exits 2 with "no key 'plot.y_gutter' in the schema", suggesting `plot.axes.y.gutter`.
- **Overlaps:** none. Round 09's P4.2 grep looked in `docs/stable/` only.

### C3 · low · The runner takes style values Paint refuses: a run's drawing fails after it ran
- **Where:**
  - `check_style` (`plot_style.py:80`) checks a number's kind, and only the four alphas' ranges (`STYLE_RANGES`), `axes.symlog_linear > 0` and `output.aspect > 0`.
  - Paint's `readStyle` refuses more (`Style.hh:281, 315-317`): `axes.frame_width` ≤ 0, `output.dpi` or `output.size` ≤ 0, `ratio.heights` ≤ 0, `ratio.gap` < 0.
- **Proof:**
  - `check_style` and `style_of` take each of those, and also a negative `curves.width`, `data.marker_size`, `legend.spacing` and `ratio.divisions`.
  - A copy of `Demo/validation` with `[plot.axes] frame_width = 0.0` and `[plot.ratio] gap = -3.0` passes `heimdall check` and `run --plan` (exit 0).
  - Paint on such a page exits 1: "[style].axes.frame_width must be above 0", "[style].ratio.gap must be 0 or more (points)", "[style].page: size and dpi must be positive".
  - mpl fails too, since its first step is Paint's `--ranges-only`.
- **Also:** the third message still names round 09's `page` table, which is `output` now (`Style.hh:315`).
- **Overlaps:** the duplicated-validation sweep below.

## The sweeps (I-138), over the files the rounds touched

- **Dead:**
  - `plot_style.without_look` (`:326`): its one caller is itself (`:334`; `grep -rnw without_look framework tests`).
  - Paint's integer branch in `curves.palette` (`Style.hh:249`) turns a ROOT colour number into text. The runner refuses a number there, and `rgba` then refuses the text with the generic message. It is N8's leftover.
- **Duplicated:**
  - The colour pattern is written twice in Python (`sweep_sets.COLOUR`, `:38`; `palettes.COLOUR`, `:19`), and twice in Paint (`Draw.hh:93`, `Style.hh:233`).
  - The style's bounds live in two places, `check_style` and `readStyle`, which disagree (C3).
  - `plotdoc.py:402-408` and `:712-718` are the same six lines: the `style_file` laid under, then the data file resolved.
- **Design:**
  - `look_of`'s skip is safe (claim 2).
  - No write of the rounds' own bypasses `write_atomic` for a file a user keeps. The page configs (`plot_pages.py:557, 727`, `plot.py:88, 140`) are derived and rewritten each drawing. `plotdoc.write_across`'s direct write (`:752`) predates these rounds.
  - Round 08 P5.1's finding, that `plot RUN --plan` writes a missing plot document, is fixed. On `Demo/nodoc/01_one` it now prints "would write …/plot.toml and its report.toml", and the folder is unchanged.
  - Rewrite coverage: `candidates` takes each work dir's `style.toml`, not Himinbjorg's, which `house_style` also reads. No `~/Himinbjorg/style.toml` exists here, so nothing was missed.
- **I-148, the numbers both Paint and `stats/` compute.** The table's `chi2_ndf`, `yield_ratio`, `yield_weighted_abs_dev`, `mean_bin_ratio` and `mean_abs_ratio_dev` (`stats/table.py:63-79`) come from Paint's totals. `stats/metrics.py` computes the same five from the measured bins, and `extra` drops a metric already in `STATISTIC_COLUMNS`, so Paint's always wins.
  - Six pages drawn by Paint into scratch (plain, wide unequal bins and empty bins, each raw and `normalise = "area"`, two curves and data) agree in all 60 numbers within 1e-9 relative. The largest gap is 1.6e-11, Paint's printed precision.
  - The duplicate is real and, on these pages, harmless. Dropping either side is I-148's call.
- **Duplicated drawing logic between `framework/plot/mpl/` and Paint's reader:**
  - by design, each backend applies the alpha rule itself (`Draw.hh:alphaOf`, `backend._alpha`), as round 08's P2.6 note decided;
  - Paint alone resolves the ranges, `auto` and `best` and hands them to mpl, so those are not duplicated;
  - the duplicate that bites is the validation (C3).

## What stays unproven

- PNGs before and after round 09, byte for byte (claim 3): no old Paint, and no build under that load.
- That a key means the same in both backends, beyond "changes both drawings" (claim 1).
- The 426 real files the rewrite wrote: no real work dir is read, and the round's report and backups are deleted (G19).
- Round 08's P1.5 judgements by the developer's eye, which are theirs.
- `test_the_runs_together_by_their_tags`'s intermittent failure (round 08's Implementation_Issues): `test_plot_stage.py` was not run here.

## The verdict

**Not sound**, on these defects:

| Id | Grade | Defect | Overlaps |
|---|---|---|---|
| C1 | medium | the curves-alike note advises a set `style = { curves = … }`, which is refused; its tests pin the text | none |
| C2 | low | `explain`'s help example `plot.y_gutter` is refused | none |
| C3 | low | the runner takes `frame_width = 0`, `ratio.gap < 0`, `dpi = 0`, …; both backends refuse them at draw time; a Paint message still says `page` | the validation duplicate |
| C4 | low | a second dry run empties `before-<n>.json`; `--verify` then passes on 0 files | I-183, I-182 |
| C5 | low | `rewrite.py --files` writes with no backup and no live-run check | I-180, I-183 |

The sweeps add `without_look` (dead), Paint's integer palette branch (dead), and two copied bodies (the colour pattern, and `plotdoc`'s six lines).
