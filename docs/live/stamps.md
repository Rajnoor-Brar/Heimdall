---
id: live-stamps
summary: stats' two stamps: the numbers' (no look) and a drawing's (stamps.json); what a rerun keeps, draws again and says; --redraw
affects: plots-statistics, plots-summary, plot-stage, commands
issue: none
---

# Stats' stamps (live)

Drawing as jobs is [drawing](drawing.md)'s; these are what a stats drawing is drawn from, and what a rerun keeps.

## Now holds

- **The numbers' stamp** (P5.1, V545; round 42 P3.3, `statstable.set_stamp`): a stat set's `inputs.sha256` is `3:<sha256>` of its spec (its own ranking in it), its lens's key, each row's measurement key, `[stats]` without its drawing keys (`summary`, `landscape_map`, `bars`, `landscape`, `formats`), `best_n`, `[ranking]` and the numbers' code (`statstable.NUMBERS_CODE`: a file that computes a table under `statistics/<set>/`: `stats/**/*.py`, `stats/analyses/` too, the engine, `statstable.py`, and `runner/measure.py`, `runner/measures.py`, which choose a set's rows and weights; round 44 P0.1: before it, a change to an analysis computed no set again); the drawing code (`DRAWING_CODE`: the bar graphs, the summary, the landscape's figure) is in none. The landscape's table is `stats.landscape.write_csv`, numbers; its figure, `plot/figures/landscape.py`, drawing (round 42 P3.4). A stored stamp of an older form is measured again once: `stats: <set>: numbers' stamp changed form (round 42: stat sets): measured again`.
- **A drawing's stamp** (P5.2, V545): `draw/stamps.py`'s `stamps.json` in each set's folder, `{job id: {stamp, look, formats, writes}}`. A bar graph's stamp holds the numbers' stamp, its slice of the look (`USES`: `colours, page`; the job is given that slice alone), its formats, the drawing code and what it draws; a view's holds no numbers' stamp but its own slice (`views.look_of`), its tables and the stops of its maps (round 44 P5.1–P5.2; the duet family's loss map is `landscape.map`) (a shipped map's name names no colour); the summary's, summary.tex's bytes and whether the PDF is copied; a summary page's, the PDF's bytes, its format, resolution and number. `pool.run(stamps=)` keeps a job whose stamp is stored and whose files are there (`Outcome.kept`, counted on the draw row as done), still asking its `after`, and records each job done at once, so a stop leaves the stamps of what it finished.
- **A set whose numbers are unchanged** keeps its numbers and folder: its tables computed in memory, its drawing listed, only the jobs whose stamps moved drawn. It says `stats: <set>: unchanged since <when>: kept` when none moved, else `stats: <set>: numbers unchanged since <when>; 3 view(s), 2 bar graph(s) and the summary drawn again (look changed: <key>)`, the key the first look key that moved, else `formats`, else `drawing code` (`… drawn (not drawn before)` for a kind new to it). A whole set drops from `stamps.json` what it no longer draws, with its files; a job drawn in other formats removes its old files.
- **Every key checked** (P5.4, G-9): `test_draw_stamps.py`'s every-key test changes each leaf of `stats/style.toml`, each errand look key and a stop of the duets' map in turn, and asserts that exactly the jobs reading it are drawn again and no table written. The summary is not among them for a key its TeX does not hold (cells inked as the look's own ink, the preamble's colours, `[page]`'s sizes): its stamp is its TeX.
- **A report's drawing** (round 42 P0.3): its stamp, `drawn.key` (`report._drawing_key`), also holds the resolved looks, `plot_style.stats_look` (stats' `style.toml`, a house `style.toml`'s `[stats]`, the errand's look keys) and `plot_style.house_style()` (a house `style.toml`'s plot keys, which it missed before too), and its drawing code also hashes `framework/stats/`'s code and TOML, `framework/draw/` and `schema/look.toml`. The trade-off: any stats look change draws the whole report drawing again, plot pages included; the per-job stamps then keep the stats jobs that did not move, and plot pages are always drawn whole (G7).
- **`--redraw`** (P5.3, V546): on `heimdall run`, `plot` and `stats`, beside `--restat`: every stats drawing drawn again, no stamp kept, nothing measured whose inputs are unchanged; a set says `… drawn again (--redraw)`, `--plan` says `set <name>: drawn again (--redraw)`. Refused, as `--restat` is, when no stats stage runs. `--restat --redraw` is `--restat`.

## Decisions

- **V545** Two stamps. The numbers' stamp holds no look, so a look, a format or a drawing choice measures nothing again; a drawing's stamp is its inputs' stamps, its sliced resolved look, its formats and its code, and a job is given only the look it hashes.

- **V546** `--redraw` draws every stats drawing again and measures nothing unchanged; plot's pages stay cleared and drawn again each time (G7), so it is stats' alone.

## Stable pages need

- `plots-statistics`: the numbers' stamp holds no look; a look, a format or bars turned on draw again and measure nothing; a set's line when it is drawn again; `stamps.json`.
- `plots-summary`: the summary typeset again only when its TeX moved; its pages kept by their PDF.
- `commands`: `--redraw` on run, plot and stats.
