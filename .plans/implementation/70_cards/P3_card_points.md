# P3 · A card as a point

### P3.1 The target · S
`to = { "<tool>/card" = true }` makes `Mapping(tag, "card")` in `quantities.mappings`, beside `seed`. It counts as reaching the tool (C7).

- **Values:** a name, or a list of names, not empty; anything else is refused naming the row.
- **Refused:** on a tool with no card (`style = "none"`), saying so; with `format`, which writes no line here. `"rivet/card" = "R"`, a string, stays an analysis option.
- **The schema's doc** of `quantity.to`, and `_to`'s own error, name the form. That of `quantity.to` and of `[tools.x].card` both say that cards are applied in the order written (C6).
- **Check:** `python -m pytest -q tests/core/errand/test_config.py tests/core/tools/test_point_plan.py`
- **Blocked by:** P2.1. **Log:** 2026-12-25, done with P3.2. The values, `format` and a key beside the card are refused as the file is read; a tool with no card when a point is planned.

### P3.2 The reading · S
In `tools_argv.py`, `step.card_base` is the table's cards, then the point's, several quantities' by (gravity, name). Each is found as `[tools.x].card` finds one; one not there is refused, `where = [quantities.setup] = soft`. `Step.card_shared` is how many are the table's.

- **It follows without more code:** a later card wins in Pythia, lies over in Sherpa, comes after in a script; the prepare's key (MadGraph's reads the base cards); the snapshot's files.
- **Whizard** takes one base card, so its table then has none; its refusal says that.
- **Order (C6):** two cards that set one key, given both ways round: the later one's value stands. One test.
- **Acceptance:** two rows are two points of one Run with two identities; an edit of one card moves that point's identity alone; a point's card equal to the table's own gives the identity a plain `card = […]` gives.
- **Seam:** `planned(…)` on a scratch errand, for Pythia, Herwig and Sherpa. **Check:** `python -m pytest -q tests/core/tools/test_point_plan.py tests/core/tools/test_generators.py tests/core/tools/test_prepare_tasks.py tests/golden`
- **Blocked by:** P3.1, P2.2. **Log:** 2026-12-25, done; 18 tests of both steps failed before. Of the named files 342 passed, 4 failed (R1, R2); compare: equal. Pythia's, Herwig's and Sherpa's cards are asked as planned, with placeholder generators (Notes N1): no tool has read one here.

### P3.3 Through an import · XS
`config_imports._rebased` makes the rows' card names absolute as it does `[tools.x].card`, for a quantity whose `to` has a `/card` entry; `./…`, `/…` and `path:…` stay.

- **Acceptance:** an errand of another assignment that imports the quantity plans the same identities as the file it came from.
- **Check:** `python -m pytest -q tests/core/errand/test_errand_file.py tests/core/errand/test_layers.py`
- **Blocked by:** P3.2. **Log:** 2026-12-25, done; its test failed before.

### P3.4 The records · S
| File | Holds |
|---|---|
| `configs/<tag>.base.<ext>` | the table's own cards alone (`card_shared`); none, no file |
| `configs/<point>/point.toml` | `[writes.<tag>] cards = [{ name, sha256 }]`, written only when the point has its own |
| `provenance.json`, `base_cards` | every point's, not the first's; a second file of the same name under its path |

- **Acceptance:** `heimdall run --plan --card pythia` names each line's card; `heimdall diff` of two such points shows the cards. A Run with no card quantity writes what it wrote.
- **Files:** `core/tools/{record_snapshot,record}.py`. **Check:** `python -m pytest -q tests/core/tools/test_snapshot.py tests/core/tools/test_snapshot_run.py tests/core/tools/test_provenance.py`
- **Blocked by:** P3.2. **Log:** 2026-12-25, done; three of its tests failed before. `--plan --card` named each line's card already. `heimdall diff` needed no code: it compares `point.toml` whole.

### P3.5 The Run's number · XS
A **varied** card is a point's own value: not in the baseline, so its edit reruns the point inside its Run. A **fixed** one is every point's, as the table's cards are: `baseline_parts` gets `fixed_cards = { setup = [<text>] }`, present only when there is one.

- **Acceptance:** an edit of a varied card keeps the Run's number, of a fixed one takes a new number; P0's compare shows every fixture baseline as before.
- **Check:** `python -m pytest -q tests/core/tools/test_serials.py tests/core/tools/test_serials_run.py`, and P0's compare
- **Blocked by:** P3.2. **Log:** 2026-12-25, done; its test failed before; every fixture baseline as before (compare: equal). A fixed card's name leaves `fixed` (Notes N5).
