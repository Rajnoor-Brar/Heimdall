# Round 09: `[plot]` by object; one spelling rule

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), 6.3 and 8.8, with gate Q6.3. Written 2026-11-16 against `fc70439`. Rounds 04, 07 and 08 change `[plot]` before this one: the statistics keys go to `[stats]` (04), the figure classes become data (07), and the style gains keys and `axes.scale` replaces `logx/logy/logz` (08). So the tree here is a draft, and P1 makes it exact against the code at pickup, then stops for the developer's word (N3). **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 08's close.

## The gate

From the index:
- **Q6.3:** `[plot]` regrouped by object, in its own round after the mpl round;
- **G5:** the rewrite;
- **N3:** a ⏸ after the tree's design.

## Found while planning (at `fc70439`)

- **`[plot]` has 35 keys and tables** (`schema/run.toml`): `backend`, `formats`, `band`, `fill_between`, `objects`, `ratio`, `y_gutter`, `x_gutter`, `x_range`, `y_range`, `logy`, `logx`, `logz`, `auto_range`, `normalise`, `void_empty`, `use_data`, `min_entries`, `range_pad`, `sets`, `looks`, `derived`, `across`, `across_from`, `draw`, `split`, `statistics`, `legend_metric`, `make_report`, `root_style`, `titles`, `legend_header`, `data`, `style` and `figures`. Rounds 04 and 08 remove `statistics`, `make_report`, `logx`, `logy` and `logz`.
- **The look lives in `[plot.style]`**, in `base.toml`'s tables: `page`, `text`, `curves`, `data`, `axes`, `legend` and `ratio`, plus round 08's `heat` and new keys. So one object has two homes:
  - the ratio pad is switched by `[plot] ratio` and shaped by `[plot.style] ratio.*`;
  - PNG resolution is `[plot.style] page.dpi`, and the formats are `[plot] formats`;
  - an axis's range is `[plot] x_range`, and its ticks are `[plot.style] axes.ticks.x`.
- **The names differ in kind:** `x_range` and `x_gutter` (an axis as a prefix) beside `[plot.style] axes.*`. `docs/rules/code.md`'s `Names` line has no rule for keys.
- **A figure may override a page key:** the `page = true` entries of `[plot]`, which `schema.keys("figure")` inherits. And a figure has its own `style`.
- **Paint reads its style by path:** `src/Apps/Paint/Style.hh` takes `base.toml` with a page's `[style]` merged over it, and refuses a path that `base.toml` lacks (`Style.hh:65`). The runner writes Paint's page document (`Page.hh`'s keys), which is not the user's tree.

## The draft tree (P1 makes it exact)

What is drawn and how it looks, by object, with one home each. `[plot.style]` is gone: its tables are `[plot]`'s, and `base.toml` holds the same tree's defaults.

| Table | Keys, with today's name where it differs |
|---|---|
| `[plot]` | `backend`, `draw`, `sets`, `split`, `objects`, `derived`, `across`, `figures`, `looks`, `style_file` (`root_style`) |
| `[plot.output]` | `formats`, `dpi` (`page.dpi`), `size` (`page.size`), `aspect` (`page.aspect`), `background` (`page.background`), `font` (`page.font`), `margins` (`page.margins`) |
| `[plot.axes]` | `tick_length`, `ticks_all_sides`, `titles_at_ends`, `title_offset`, `label_offset`, `auto_range`, `range_pad`, `grid`, `symlog_linear` |
| `[plot.axes.x]`, `[plot.axes.y]`, `[plot.axes.z]` | `scale` (`axes.scale.<a>`), `range` (`<a>_range`), `gutter` (`<a>_gutter`), `ticks` (`axes.ticks.<a>`) |
| `[plot.curves]` | `palette`, `width`, `errors`, `fill`, `band_alpha`, `fill_alpha`, `band`, `between` (`fill_between`), `normalise`, `void_empty`, `min_entries` |
| `[plot.data]` | today's `[plot.data]` (the reference file and map), `use` (`use_data`), `colour`, `marker`, `marker_size`, `x_bars` (`[plot.style] data.*`) |
| `[plot.ratio]` | `show` (`[plot] ratio`), `range`, `limits`, `heights`, `divisions`, `decimals`, `gap` |
| `[plot.legend]` | `position`, `inset`, `spacing`, `symbol`, `gap`, `header` (`legend_header`), `metric` (`legend_metric`) |
| `[plot.text]` | `title`, `labels`, `legend`, `header`, `page_title`, `corner`, `side` (sizes) |
| `[plot.titles]` | today's `titles` |
| `[plot.heat]` | `map` |
| `[plot.across_from]` | unchanged |

A figure overrides with the same tree under it, as `[plot.figures.<f>.axes.y] scale = "log"`, and its `style` table goes.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the tree](P1_tree.md) | every key of `[plot]`, `[plot.style]`, `base.toml` and a figure has one new home in a table; ⏸ the developer's word | round 08's close | S |
| [P2 the schema, `base.toml`, Paint](P2_schema.md) | the schema and `base.toml` hold the tree; Paint reads it; the runner reads it | P1 | L |
| [P3 the spelling rule](P3_spelling.md) | `code.md`'s `Names` has the key rule; the schema test refuses a key that breaks it | P2 | XS |
| [P4 the rewrite, the doc](P4_close.md) | the work dirs' files in the tree; the live doc's last state | P3 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **Paint rebuilds,** and the C++ tests, as round 08's "How a step is done" says: one target, never `all`.
- **The live doc** is `docs/live/plot-tree.md` (`id: live-plot-tree`, `affects: errand-file, plots, plots-style, outputs`).

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| One tree for the drawn and the look | `[plot.style]` folded into `[plot]` by object | Q6.3, 6.3 |
| `base.toml` | the same tree's defaults, so Paint's `Style.hh` reads the new paths | one shape, one place a default lives |
| Paint's page document | unchanged where it is Paint's own (`Page.hh`), and the runner writes it from the tree | the user's tree is not Paint's wire format |
| What is measured | stays out of `[plot]` (round 04 put it in `[stats]`) | 6.3, 6.4 |
| The key rule | P3.1's text | 8.8 |

## Always / Never

- **Always:** test `heimdall explain plot.<path>` for every new path, and for every old one, which is refused as unknown. The table `OLD_TO_NEW` lives in the test and the rewrite, never in `framework/`.
- **Never:** keep an old path as an alias.

## Progress

| Phase | Status |
|---|---|
| P1 | P1.1 done: the table rechecked 2026-11-29 at `b173eec` (two rows gone with round 04, the figure classes' three rows added; `tree.py` empty). **The developer's word, 2026-11-29: build it as written**, and the rewrite may back up, write and verify without stopping again. |
| P2 | done: `886b383` (the tree in the schema, base.toml, Paint, the runner, the fixtures and tests). The fast suite: 20 failures, each fixed and rerun (176 passed). |
| P3 | done: `b3f663a` (the spelling rule, `test_key_spelling.py`, no allowlist, no key renamed). |
| P4 | P4.1 written 2026-11-29: 426 files, verified; work dir 1's backup was overwritten by the seam and rebuilt for 408 of 415 files (P4.1's log). A study was live in work dir 1 during the write (P4.1's log). P4.2: the live doc in `b9ace3b`; the drawing suites pending; the full slow suite once, at the end of the rounds. |

## The ledger

| Audit item | Step |
|---|---|
| 06 6.3 one tree by object | P1.1, P2.1–P2.4 |
| 06 6.3 check: each key one home; `explain plot.<key>` one answer | P2.4 |
| 08 8.8 one spelling rule in `code.md`, and the schema test | P3.1 |
| 08 8.8 `queued-to` | round 01 |
| 08 8.8 `event_count` | round 06 |
