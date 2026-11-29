---
id: live-v3-model
summary: The model speaks the errand file's words: config.parse reads the file as written, and nothing translates it to v2.
affects: errand-file, data-model, identity, glossary
---

# The model speaks v3 (live)

## Now holds

- `config.parse` reads an errand file's own tables (`file`, `errand`, `cfgs`, `tools`, `quantities`, `plot`, `stats`, `ranking`, `report`, `cluster`, `heimdall`). Its readers are in `config`: `_read_errand`, `_read_cfgs` (an `events` list is one configuration per count, `<name>_<count>` in the folder `<folder>_<count>`, its family in `Errand.families`), `_read_quantity` (`points` rows, `to`, `fields`, beams), `_to`, `_beams` and `_compounds`. Nothing builds a v2 table, and `framework/runner/v3.py` is gone.
- Imports, presets, `drop`, `only`, `-D` and `[file.vars]` work on the file's tables, in its names: `-D cfgs.pdf.vary=[]`, `drop = ["cfgs.two"]`. `-D errand.event_count=5` is an unknown key, with `events` as the nearest.
- One schema, `framework/schema/run.toml`, holds the file's tables in its names: `file`, `errand`, `cfg` (`[cfgs.<name>]`), `quantity`, `point` (a row of `points`), `tool`, and `plot` onward as before. `config.parse` checks each table by it (`schema.check(table, "cfg", …)`); an unknown key's hint names the table that has it. A seed's words are `[errand.seed].choices`.
- `run.schema.json` is the one editor schema, of that tree; `#:schema <Heimdall>/framework/schema/run.schema.json`.
- `heimdall explain` takes the file's names, `cfgs.vary`, `cfgs.<name>.threads`, `tools.card`, `quantities.<q>.points.label`, and titles a key by its table as written (`[cfgs.<name>].vary`). An old key is refused with the nearest (`errand.event_count`: `errand.events`); `[run]` meets the ordinary error, its "is now" gone (V402).
- A top-level table no errand file has (`[prelim]`, `[static]`) is refused in the file that writes it, an imported one too, with at most a closeness guess.
- `Errand.raw` holds the file's tables after imports, vars and `-D`. `--show-config` and each configuration's `origins` name the file's keys and places: `events`, `chain`, `vary`, `folder`, `seed`; `[cfgs.<name>]`.
- The model's fields hold one key's value under that key's name:
  - `Configuration`: `folder`, `events`, `vary`, `chain`, `fixed`, `seed` (`"identity"`, `"random"`, `"manual"` for a swept quantity's seeds, or an integer from 1; `config_model.seed_parts` gives a plan its `seed_type` and `manual_seed`);
  - `Errand`: `configuration` (`[errand].configuration`) and `fixed`; the method that finds a configuration by name, else the file's, is `Errand.pick(name)`;
  - `Tool`: `uses` (the table's name when not written), `card`, `output`;
  - `plotdoc.DocConfiguration` renames with `Configuration`: `folder`, `vary`, `fixed`.
- The four model classes have slots: a misspelt field is an `AttributeError`.
- A message names a key as the file writes it, built once by `schema.key_path`: `[cfgs.pdf].vary`, `[tools.rivet].card`, `[errand].events`. No loader or planner message names `[errand.cfgs.*]`, `[prelim]`, `[config]`, `static`, `sweeps`, `seed_type`, `manual_seed`, `baseconfig` or `output_file` (`tests/runner/test_messages_v3.py`).
- A card's path root is `"card"` (`paths.ROOTS`): configs/<A>/, else beside the file naming it.
- What is stored keeps its names: a tool's identity part is keyed `"tool"`, a baseline keeps `seed_type`, `manual_seed`, `tool` and `output_file` (`serials.STORED`), and a record's `events` and `seeds` are as before. No identity, seed or baseline moved: `tests/golden/identity_parts.json` is unchanged.

## No longer holds

- `v3.translate`, `v3.v2_path`, the private marks (`_v3`, `_family`, `_keep`, `_silent`) and `config._marks`.
- `Configuration.label`, `event_count`, `sweeps`, `tools`, `static`, `seed_type` and `manual_seed`; `Errand.default_configuration` and `static`; `Tool.tool`, `baseconfig` and `output_file`. `Errand.configuration(name)` is `Errand.pick(name)`.
- The note that a `manual_seed` is unused under another seed type: one `seed` cannot hold both.
- "unknown section [x]": a top-level table the file does not have is "unknown table [x]".
- `framework/schema/v3.toml`, `run.v3.schema.json`, `schema.v3_entries`, `v3_tables`, `json_schema_v3`, `RUN_GIVES`, `V3_HOMES`; run.toml's tables `config`, `configuration`, `prelim` and v2's key names (`event_count`, `sweeps`, `label`, `static`, `seed_type`, `manual_seed`, `values`, `tags`, `labels`, `styles`, `key`, `target`, `tool`, `baseconfig`, `output_file`); `house.V3_NAMES`.
- The editor schema of v2's tree.
- `explain`'s `[run] is now [errand]`, and its v2 entries for `static` and the v3 names (V402: a retired name meets the ordinary error).
- The path root `"baseconfig"`.

## Stable pages need

- done: `docs/stable/internals/data-model.md` names the fields, `Errand.pick`, `families` (this session may edit stable pages).
- done: `guide/failures.md`'s example key, `internals/runner.md`'s `vary`, `start/model.md`'s `NN_<folder>`.
- done: `docs/stable/guide/errand-file.md` names `run.toml` as code and `run.schema.json` on its `#:schema` line; `internals/layout.md` and `docs-system.md` name one schema.
- The glossary's rows, for the crystallise (`start/model.md`'s Words):
  - **configuration**: a named recipe in an errand, `[cfgs.<name>]`: what it varies (`vary`) and fixes (`fixed`), its `chain`, `events`, `threads`; a list of `events` is one configuration per count;
  - **chain**: a configuration's tools in order, `chain = [...]`: an entry a tool table's name or a group of them; `[errand]`'s when the configuration gives none;
  - **vary**: the quantities a configuration's points move through: a string an axis, an array an entangled group, `{ points = [...] }` listed rows; `[]` one point;
  - **fixed**: the point a quantity takes where nothing varies it: its own `fixed = "<tag>"`, over which a configuration's `fixed = { quantity = "<tag>" }` wins.

## Decisions

- **V418** The model speaks the file: one schema, `run.toml`, holds the errand file's tables in its names, and the model's fields are those keys. What is stored keeps its names (a baseline's `seed_type`, `manual_seed`, `tool`, `output_file`; an identity part's `"tool"`), so no identity moves.
- **V419** A top-level table no errand file has is refused in the file that writes it, an imported one too.
- **V420** A message's key path is built by one helper, `schema.key_path`, in the file's names.
