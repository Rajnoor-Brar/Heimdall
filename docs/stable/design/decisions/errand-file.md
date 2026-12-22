---
id: decisions-errand-file
summary: why an errand file is read as it is: forms, imports, vars, defaults, paths
---

# Decisions: the errand file

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V13** A leading `./` means the work dir's root; `../` is an error. Gave up: paths relative to the current folder. Amended by V229.
- **V54** Correctness fixes: Rivet options go parent → child (table, inline, quantity); a custom `executable` is built under `build/` or refused.
- **V55** One schema holds every key once, and `"default"` means "keep it as it is": the parent's value, or nothing set at the top.
- **V56** Configurations share keys through `extends` and imports; this file wins. A quantity or configuration is replaced whole, a tool table merges.
- **V59** Cards: each key once; the runner's keys reported; the tool checks the card.
- **V79** Break and migrate: old forms are refused with a hint, and `heimdall migrate` rewrites them. Configs are migrated only on the user's word.
- **V93** `[config]` (v3 `[file]`) says how a file is read: `import`, `master`.
- **V94** Imports nest depth-first and cross assignments; a circle is refused.
- **V95** An import may take part of a file (`only`) and `drop` keys; a misspelt name is refused rather than ignored.
- **V96** `{var:name}` is replaced after imports and `--set`, before any check, so identity sees only the result.
- **V97** `[file.meta]` records the stack a file ran with, and warns rather than gatekeeps.
- **V98** Configurations are their own table, so a misspelt one is an error instead of a configuration.
- **V99** `[errand]` is what every configuration starts from.
- **V100** An import's location rule is per folder.
- **V101** An imported file's vars come with what is taken of it.
- **V128** The third form is read as the second, table by table: same points, folders and identities. Gave up: one reader's simplicity, for one release.
- **V129** `--plan --card <tag>` prints a card, each line with its origin.
- **V130** `heimdall migrate --v3` rewrites a v2 file, comments kept.
- **V131** A v3 configuration with no serial gets its number from the runner; `"default"` has one meaning.
- **V136** Docs match the code: every whole example in the docs loads through the real parser.
- **V179** A configuration's own cards and data (`vars`, `data`); only the sets it picks are checked against its points.
- **V188** `[heimdall]`: a command's flags in the errand file. Narrowed by V190.
- **V190** `[heimdall]` takes preference switches only, since a flag that changes results belongs in the file's own keys.
- **V225** `[run]` → `[errand]`, `project` → `assignment`.
- **V226** A plot document's `[source]` uses those names.
- **V227** The code uses those names: `RunConfig` → `Errand`.
- **V229** A bare name is beside the file naming it, not rederived from `<A>/<E>`.
- **V268** The card a tool reads keeps no scaffolding for human reading. What each value is and where it came from goes in `cards/<tag>.json` and in `--plan --card`, not in comments.
- **V269** A `free` folder refuses a setting twice in one card. Across sources, the last source wins: a later base over an earlier one, the point over the bases, and the runner last. A `sequential` folder refuses nothing, since its repeated keys are scoped by its commands.
- **V270** The order is the folder's, `[card] order`, and the code knows no tool. Where order is meaning it is kept: a sequential base, the leading keys, a group's commands.
- **V379** Heimdall's presets are files in the checkout, `framework/schemas/presets/`, named `heimdall:<name>`: a default is read as a config is, from one place, never from Himinbjorg or a work dir.
- **V380** Presets are the file being run's alone, before its imports: one layer, which a shared imported file cannot turn off or add to.
- **V381** The defaults' one owner is the default preset, not a flag in the registry: what a config that says nothing gets, read as a config is, and changed in one file.
- **V382** The default report is a list in the default preset, made today's by two features any recipe has (`set = "*"`, a `stats` section with no set): one place says what a report shows when told nothing.
- **V383** A plot document names its presets and is read with them as they are now: a document keeps the user's choices, and a change to a preset reaches every Run drawn after it; the snapshot's copy keeps what the run read.
- **V384** An errand's name is its configurations' when it names none: a file whose configurations each go to their own folder need not invent one; what is made for the errand as a whole asks for it.
- **V421** Every table of a file is checked because the schema's tree places it, never because a caller remembered it. A table the tree does not place is refused where it is written.
- **V422** A tool table's unknown keys are its folder's options: the walk passes them to `tools`, which checks them when it plans the tool.
- **V402** Scorched earth: an errand file has one form, and a form retired is the schema's unknown key, table or value, with no rename table, no "is now" message and no rewriter in the package. The developer's work dirs were rewritten once, by a script outside it, dry run first.
- **V403** A statistics table of another format is refused, hint `heimdall u-res stats <AER> --restat measures it again`: a table is remade from its pages, which is its own way on.
- **V404** A record with no `format`, or no snapshot, is refused with "run it again"; nothing gives an old Run a snapshot, a format or a baseline after the fact.
- **V405** The TLatex label check stays: it checks a value, not a retired name. Its hint is the LaTeX alone.
- **V406** `migrate`, `records`, `score`, `deck`, `stats` and `setup --project` are deleted, not kept as stubs that name their successors.
- **V418** The model speaks the file: one schema, `run.toml`, holds the errand file's tables in its names, and the model's fields are those keys. What is stored keeps its names (a baseline's `seed_type`, `manual_seed`, `tool`, `output_file`; an identity part's `"tool"`), so no identity moves.
- **V419** A top-level table no errand file has is refused in the file that writes it, an imported one too.
- **V420** A message's key path is built by one helper, `schema.key_path`, in the file's names.
- **V428** One word, one meaning: the word table above, applied to every key, help and message.
- **V429** A Run's tag is its **mark**, keys, command, file and axis together, so `tag` keeps the one meaning a point's name is built from.
- **V430** A merge entry keeps `tag`: the merged curve is a new value of its quantity, and the tag is that value's.
- **V448** The assignment names what an errand makes (records, results, builds, library entries); the folder names where its file is. A study's files may be grouped by subject while their Runs stay in one assignment.
- **V451** One resolver for every choice of values: a set, `fixed`, `--points` and the points grammar read one spec, so a word that works in one place works in all.
- **V452** A bundle includes bundles, `all` among them, in the order named, then its own tags: a group is built from groups without restating them, and `!` trims what was included.
- **V453** A configuration's points are one expression, `{}` a product and `[]` a sum, every value chosen by the one value spec (V451).
- **V454** A single product compiles to the sweep's axes, a quantity each with the values it chose; a sum of terms compiles to one listed group. A grid stays a grid for bands, totality and reports (the developer's answer, 2026-11-30).
- **V455** A term's missing quantity takes its fixed value, and a point is named by every quantity the expression names: the points of different terms are told apart, and their identities are what the same choice made before.
- **V457** A Run's folder is `<prefix tags>_<folder>_<suffix tags>`, built in one place (`config_model.name_of`); `configuration.folder` is the bare label, an events list's count the default suffix's tag (Q9, form A: folder names alone, no Run axis).
- **V458** A configuration that names no serial has one Run, and behaves as a set serial does: a changed baseline is refused there, unless `--overwrite` or `--rerun` says otherwise.
- **V459** The serial is read from the record (points.json, the `run started` event, a Run document's `[source]`), the folder's digits only for a record older than the field; a record is never rewritten.
- **V462** A retired `vary` is refused by the schema's own unknown-key check, its did-you-mean by spelling (`vars`), not `points`. Accepted by the developer, 2026-12-01; a hint naming `points` would be a one-line alias table.
- **V637** `[slurm.overseer] cpus` has its default in the schema alone.
- **V639** `[runs]`, how often the staff speak and when one is lost, is a machine's: its defaults are in `schemas/defaults/runs.toml`, not among an errand's keys.
