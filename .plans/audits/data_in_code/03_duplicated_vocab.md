# Duplicated vocabulary: one word list, several copies

<a id="c1"></a>
## C1 · The line-style words exist four times, in two orders · P2 · confirmed

| Copy | Where | Order |
|---|---|---|
| `CURVE_LINES` | `framework/runner/plot_figures.py:88` | solid, dashed, **dashdot, dotted** |
| `CURVE_LINES` | `framework/runner/sweep_sets.py:30` | solid, dashed, **dotted, dashdot** |
| inline choice lists | `plot_figures.py:71` `STYLE_CHOICES`, for `axes.grid_look.{major,minor}.style` | solid, dashed, dotted, dashdot |
| `_LINES` (name → matplotlib code) | `framework/plot/mpl/backend.py:40` | solid, dashed, dotted, dashdot, and `""` |

The two `CURVE_LINES` have the same name and differ in order. `sweep_sets.py` uses its order as **behaviour**: `CURVE_LINES[slot % len(CURVE_LINES)]` (`:722`) gives a sweep's curves their line styles; `plot_figures.py`'s is only validation (`plot_style.py:192`). So a sweep's third curve is dotted, and an error message says "solid, dashed, dashdot, dotted". Neither is wrong today; changing either silently changes the other's meaning.
**Move to:** `base.toml`/`run.toml` `choices` for the validation list (C2), and the *cycle order* stays one constant in code (`sweep_sets.LINE_CYCLE`), imported by `plot_figures`. `_LINES` stays in the backend: it is matplotlib's translation (E1).
**Closes when:** `grep -n 'CURVE_LINES =' framework` has one hit; a test pins the cycle order a sweep's curves get (the third curve of a sweep is dotted).

<a id="c2"></a>
## C2 · The look keys' accepted values and ranges are code · P2 · confirmed

- `framework/runner/plot_figures.py:71` `STYLE_CHOICES` (71 leaves, 30 keys: `output.font`, `axes.grid`, `axes.*.scale`, `legend.position`, `curves.errors`…), `:92` `STYLE_RANGES` (18), `:21` `LEGENDS`, `:31` `AXIS_SCALES`, `:35` `TITLE_SLOTS`; `plot_style.py:93` `BOUNDS` (six lambdas with their messages).
- The runner's own keys carry `choices` and `min` in `framework/schema/run.toml` (32 `choices` entries); `framework/plot/style/base.toml` carries **none** (`grep -c choices` is 0).
- Consequence, read in `schema.py:486` `_look_json`: the editor's JSON schema types a look key from its *default's* Python type alone (`"boolean"`, `"number"`, `"array"`, `"string"`), so `output.font`, `axes.grid` and `curves.errors` complete as free strings in the editor while the same words are refused at `heimdall check`. `docs/reference/settings` is generated from the same entries, so the accepted values of a look key are in no generated page either (not re-checked page by page).
**Move to:** `base.toml` entries (or a `base.schema.toml` beside it) gain `choices`, `min`, `max`; `check_style` reads them; `_look_json` emits `enum`/`minimum`/`maximum`. Lambdas in `BOUNDS` become `min`/`max` (`> 0` as `exclusive_min = 0`).
**Stays:** `PLACEHOLDER` (`:44`, a regex) and anything that branches on a value in a backend.
**Closes when:** `STYLE_CHOICES`, `STYLE_RANGES` and `BOUNDS` are gone; `heimdall utils explain axes.grid` and the editor schema both list `none, major, both`; every refusal text a test pins is unchanged or updated in the same commit.

<a id="c3"></a>
## C3 · Key lists that mirror a schema table · P3 · plausible

`framework/stats/ranking.py:73` `KEYS` (16 words, "in Settings' order") against `run.toml`'s `[ranking]` keys; `plotdoc.py:171` `SOURCE_KEYS` (16) for `[source]`; `sweep_sets.py:25` `SET_KEYS`, `:48` `LOOK_KEYS`; `cli_parse.py:625` `PREFERENCES`. Read, not diffed key by key. `I-200` already lists the same family ("`schema.FIGURE_OWN` and `TABLES`, hand copies of `run.toml`").
**Closes when:** each list is derived from `schema.keys(<table>)`, or a test asserts equality with it; a `[ranking]` key added to `run.toml` alone fails a test.
