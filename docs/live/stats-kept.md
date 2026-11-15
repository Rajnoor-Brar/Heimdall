---
id: live-stats-kept
summary: a set whose numbers' inputs are unchanged keeps its statistics/ as it is; inputs.sha256, the stamp; heimdall plot --restat
affects: plot-stage, plots-statistics, commands
---

**Now holds:** after a set's statistics are measured, `statistics/<set>/inputs.sha256` is written, last, beside `statistics.csv` (`statstable.STAMP`). It is the stamp of what the numbers were made from (`statstable.stamp_of`): the sha256 of a canonical JSON of
- each page's name and the sha256 of the `stats.json` Paint wrote beside its config, in name order (none for a page Paint failed on this time);
- the errand's `[stats]` and `[ranking]`, and the set's own `ranking`;
- the formats its bar graphs are made in;
- the statistics code: one sha256 over the files `statstable.CODE_FILES` names (`framework/stats/*.py`, the bar, document, layout, typeset and webpage figures, `statstable.py`), once a process.

At the next drawing or measuring, each set's stamp is computed before its folder is cleared. When it equals the one there and `statistics.csv` is there, the set is kept: its folder is not touched, byte for byte, and one line says `stats: <set>: unchanged since <the stamp's time>: kept`. Otherwise the folder is cleared, measured and stamped. The skip is per set. Paint still reads every page; what is saved is the tables, the bar graphs and the summary. A title, a colour or any other style alone changes no stamp, because Paint's numbers do not change. A member's YODA with other numbers changes its pages' `stats.json`, and so the stamp. A set with no stamp (measured before this, or stopped half way) is measured. The metric figures are drawn as before, from the pages' numbers.

`heimdall plot --restat` measures every set, whatever its stamp; `--stats-only` always does. The step's last line counts the sets kept; when every set was kept it says so and names `--restat`.

**No longer holds:** every drawing that measures clears and rewrites each set's `statistics/<set>/`.

**Decisions:**
- **V353** The stamp hashes what Paint measured (`stats.json`), not the YODAs or the page configs: style alone never measures again, and numbers that changed always do.
- **V354** `--stats-only` and `--restat` measure whatever the stamp says; `--restat` is a mode (`NOT_PREFERENCES`), never a preference.
- **V355** `--restat` with `--no-stats` is refused, as `--stats-only` with `--no-stats` is.

**Stable pages need:** [plot-stage](../stable/internals/plot-stage.md): the stamp, the skip, `--restat`; [plots-statistics](../stable/guide/plots-statistics.md): `inputs.sha256` in a set's folder, and when a set is kept; [commands](../reference/commands.md) is generated.
