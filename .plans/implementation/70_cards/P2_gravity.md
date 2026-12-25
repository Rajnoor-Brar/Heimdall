# P2 · Gravity

### P2.1 The key · S
`[quantity.gravity]` in `framework/schemas/run.toml`, `type = "int|table"`, its doc one line. Left out, a line takes its tool's own gravity for that setting (P1.1), else 0; given, the quantity's stands, a 0 too. `Quantity.gravity`, `Mapping.gravity`; `quantities.mappings` fills the second for each tool.

- **A table's keys** are a tool table's name or its folder's, as `to`'s are; the table's name wins. A name that is neither is refused with `did_you_mean`. A bool or a float is refused.
- **A compound quantity** hands its gravity to every field (`config_model._read_quantity`).
- **Refused:** a gravity on a quantity that writes no card line in any tool table of the errand (only a flag, an option, a config key or a seed): `gravity orders a card's lines, and this quantity writes none`.
- **Files:** `core/errand/{config,config_model,quantities}.py`, the schema. **Not** `Override`: it stays three fields.
- **Check:** `python -m pytest -q tests/core/errand/test_config.py tests/core/errand/test_schema_walk.py tests/core/errand/test_key_spelling.py`
- **Log:** 2026-12-25, done, in one commit with P2.2. `Quantity.fields` names a compound's fields, so that its refusal asks all of them; it is asked as a point is planned, where the tools' own mappings are known. The new key is listed in `added_keys.toml`.

### P2.2 The order · S
A quantity's gravity goes in its `Entry`, over the tool's. Built-ins and `settings` have the tool's; the footer and the seed keep their place.

| Card | Order |
|---|---|
| `free` | every setting by (gravity, name); then each particle's lines, as written, stable by gravity |
| `sequential` | the base as written; the point's lines by (gravity, name); the footer; the seed |
| `render` | the overrides handed to `render.py` by (gravity, name) |

- **Acceptance:** -1, 0 and 2 come in that order in a Pythia, a Herwig and a MadGraph card, against their names' order; equal ones by name; `{ mg = 2, pythia = 0 }` moves one card alone; one of -1 stays after `Tune:pp`; a point that moves nothing keeps its identity.
- **Seam:** `cards.write`; `planned(…)` for the render card. **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/core/tools/test_process_generators.py tests/core/tools/test_generators.py tests/golden`, and P0's compare: no card, no identity differs.
- **Blocked by:** P2.1, P1.1. **Log:** 2026-12-25, done. Of the 20 new tests, seven are of the order; all failed on the old code. Of the named files 358 passed, 2 failed (R1); compare: equal, 46 configurations, 197 points; golden: anything else 0.

### P2.3 A key that is not read is refused · XS
As the folder is read, beside `_check_inert` (`tools_folders.py:159`): `group` or `reads` in a card that is not `append` and `free`, `refused` in one that is not `append`, and `[card.gravity]` in one of style `none`.

- **Check:** `python -m pytest -q tests/core/tools/test_tool_packages.py tests/core/tools/test_plugin_folder.py`
- **Blocked by:** P1. **Log:** 2026-12-25, done: `tools_folders._check_read`. Its five tests are in `test_tool_path.py`, where a work dir's folders are; they failed before.

### P2.4 Whizard's base may not replace a quantity · S
`standard/tools/whizard/render.py` refuses a base card that assigns a name the point sets too, as it does for `owned`: `the base card sets mW, which [quantities.mw] = hi sets too`, `where` its line, hint `take it out of the base card: Whizard runs the base last, so its value would win`.

- **Names** are compared as `owned`'s are, `?` and `$` kept.
- **Acceptance:** the case found while planning is refused; the fixture's `ep.sin` is not.
- **Check:** `python -m pytest -q tests/core/tools/test_process_generators.py tests/golden`
- **Log:** 2026-12-25, done; its test failed before. The fixture's `ep.sin` renders as before (golden: anything else 0).

### P2.5 The marker · S
A line of a `sequential` base card that is a comment saying `heimdall: settings` is where the point's lines go, in place of the end.

- **How:** `cards.parse` finds it before the comments go, and gives `Source.at`, the number of entries before it; `cards.merge` puts the sorted source there.
- **Refused, each naming its line:** two markers in one tool's cards; one inside `{ … }`; one in a card that is not `sequential`.
- **Acceptance:** a Herwig base with the marker before `insert …` has the point's lines there and the footer still last; a card without one is byte for byte as before.
- **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/golden`
- **Blocked by:** P2.2. **Log:** 2026-12-25, done; eight tests failed before. A line below the marker that sets what the point sets is refused too (Notes N4). A `render` card's marker is refused where its bases' directives are read, since the runner does not parse one.
