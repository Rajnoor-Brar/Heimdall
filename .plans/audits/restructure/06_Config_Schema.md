# 06 · Errand files: legacy, schema vetting, key layout, logic as data

Source: `Prompt.md`: "proper schema vetting (also no legacy support, like the `file.schema` option; scorched earth behaviour)"; "organisation of TOML keys, unnecessary headers or subheaders, confusing nesting"; "logic as data … hardcoded values, parameters, key-value pairs, defaults better stored in TOML". Stage 1, read at `fc70439`.

## Findings

### 6.1 Scorched earth: what goes · high · confirmed by reading
Read today, each only to accept or refuse an older form:

| What | Where | Size |
|---|---|---|
| The v2 dialect, and `[file] schema = 2 \| 3` that picks it | `runner/v3.py` (v3 translated into v2's tables), `schema/v3.toml` (`reads`, `renamed`, `gone`), `schema/run.v3.schema.json` beside `run.schema.json` | 421 + 126 lines, two generated schemas of 152 KB and 204 KB |
| Old key names read from records, refused in configs | `config.renamed` and its tables (`config.py:551-717`: `PAGE_KEYS`, `OLD_TITLES`, `FIGURE_KEYS`, `OLD_CLASSES`, `RANKING_TABLE`, `RANKING_KEYS`, `OLD_CATEGORIES`, `OLD_SECTIONS`), `OLD_PLACEHOLDERS`, `REPLACED`, `metrics.ALIASES`, the `LENIENT` load | 167 lines |
| Old forms refused with a hint | `config.check_plot`'s `FIGURE_TABLES` and `RETIRED_BACKENDS` (`config.py:1964-1972`), `plotdoc.refuse_old_source`, `paths.RETIRED` and `check_retired`, `tools.EXPORT`, `{repo}` | |
| Old layouts probed on every command | `cli._main` (`cli.py:4199-4214`): `hep.toml`, `output/`, `logs/`, `plots/<backend>/` | |
| Rewriters | `migrate.py`, `records upgrade`, `plotdoc.upgrade` | 1,720 lines + |
| Retired commands | `stats`, `score`, `deck` | file 02 |

**A contradiction to settle (gate Q6.1).** `docs/rules/code.md` says: "A breaking config form: refuse the old form with a hint, and teach `heimdall migrate` to rewrite it." The prompt says no legacy support, scorched earth. Both cannot hold. Scorched earth here means: an old key is an unknown key, refused by the schema's own "unknown key" error with `did_you_mean`; no rename table, no migrate. The rule in `code.md` changes on the developer's word.
**The cost it carries (I-21):** every Run recorded before v3 holds a v2 snapshot in `records/…/<R>/config/`, and `plot`, `status`, `runs --resume` and `--again` read it. Scorched earth refuses those Runs. Options for gate Q6.2: (a) the real work dirs' records rewritten once, by a script outside Heimdall, before the deletion (a write into work dirs: ask first); (b) old Runs refused, their pages kept as drawn; (c) a snapshot-only v2 reader kept, which is legacy support. Recommended: (a), with a dry run over both work dirs first.
**Overlaps** I-20, I-21, I-25, I-26, I-29. **Check:** `runner/v3.py`, `migrate.py`, `schema/v3.toml` and `run.v3.schema.json` gone; `grep -rn "retired\|renamed\|OLD_" runner/` finds no table; the identity golden file unchanged.

### 6.2 The schema checks what it is handed, and not every table is handed to it · high · confirmed by reading
`schema.check` (`schema.py:126`) is called 20 times, each by a hand-written checker that knows which table to pass (`config.py:1419-1992`, `sweep.py:358`, `plotdoc.py:885`). What no caller passes is not checked: a plot document's `[plot]` (I-161, seen on a real study's document). And on top of the schema, `check_plot` (`config.py:1960-2072`, 110 lines) hand-codes which keys each figure class takes and needs, in 25 `if kind …` branches. **Proposed:** one walk from the file's root, table by table, by the schema's own tree (`[sections]` and each table's subtables), so a table is checked because it is there, not because a caller remembered it; and the class rules as schema data (`[figure_class.<c>] needs = […]`, `takes = […]`), as I-42 proposes. **Overlaps** I-42, I-161. **Check:** a test writes an unknown key at every table depth of a config and of a plot document and finds each refused naming its place; `check_plot` has no `kind ==`.

### 6.3 Drawing options live in two tables with two styles of name · medium · confirmed by reading
A page's options are split between `[plot]` page keys (`logx`, `logy`, `logz`, `x_range`, `y_range`, `x_gutter`, `ratio`, `formats`, `titles`, `legend_header`, `legend_metric`; `schema/run.toml:709-1074`) and `[plot.style]`, whose tables are `base.toml`'s (`page`, `text`, `curves`, `data`, `axes`, `legend`, `ratio`). So the ratio pad is switched in `[plot] ratio` and shaped in `[plot.style] ratio.*`; PNG resolution is `[plot.style] page.dpi` and the formats are `[plot] formats`; the axes' log switch is `[plot] logy` and their ticks `[plot.style] axes.*`. Names differ in kind too: `logx` against `x_range` and `x_gutter`. **Proposed (gate Q6.3):** what is drawn and how it looks in one tree by object: `[plot.axes.x] log, range, gutter, ticks, title`, `[plot.ratio] show, range, heights`, `[plot.output] formats, dpi, size, background`; what is measured stays out of `[plot]` (6.4). **Check:** each key has one home; `explain plot.<key>` gives one answer for each of today's keys.

### 6.4 Statistics are configured in four places · medium · confirmed by reading
`[stats]`, `[ranking]`, `[plot] statistics` (a bool: measure or not; its note holds the metrics' definitions, `run.toml:998-1010`) and `[plot] legend_metric` (a metric's choices written out again, `:1012`). The metrics' list and definitions belong to `stats/metrics.py`'s registry, generated into the reference. **Proposed:** `[plot] statistics` goes (01, 1.4); `legend_metric`'s choices are read from the registry; the note links to the registry's reference. **Check:** the metric names appear once in `schema/run.toml`.

### 6.5 One `[heimdall]` key has two spellings · low · confirmed by reading · closed 01/P5.3
`heimdall_flags`' `dest_of` (`cli.py:3923`) turns `-` into `_`, so `queued-to` and `queued_to` are both accepted; the docs and tests write `queued-to`, where every other key in every table is `snake_case`. **Check:** one spelling, the other refused as unknown.

### 6.6 Logic as data: what should move, and what should not · medium · confirmed by reading
`runner/`, `plot/` and `stats/` hold 235 module-level constant tables (`^[A-Z_]{4,} = {…|(…|[…`). Most are code-owned and right where they are. Those that are a user's choices or a design's rules:
- the figure classes' rules (6.2; `check_plot`), and `FIGURE_PLANS` (`plot.py:1946`), which says each class's outputs: one `figure_classes.toml`;
- the colours: `document.py:23-35`, `bars.py:246-247`, `typeset.py:476`, `house.py:569-574` (`STATE_STYLE`, `COUNT_STYLE`): `palettes.toml` (05, 5.4) and a `[terminal]` table;
- the rename tables (6.1): deleted, not moved;
- the queue's and view's timings (`runs.QUEUE_POLL`, `BEGIN_WAIT`, `LiveView.BAR`, `refresh_per_second=4`): constants, left.
**Check:** the figure classes and palettes are TOML read by one loader; no colour literal in `runner/`.
