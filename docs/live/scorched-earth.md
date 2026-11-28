---
id: live-scorched-earth
summary: One errand-file form: a file that is not v3 is refused, and an old key or table is an unknown one, with no rename named.
affects: errand-file, failures, validation, glossary
---

# Scorched earth (live)

## Now holds

- An errand file has one form. A file with an `[errand]` and none of `[file]`, `[cfgs]` or an `[errand] chain` is refused: `not an errand file of this Heimdall: it has no [file], [cfgs] or [errand] chain`, hint `docs: errand-file`. A file with no `[errand]` (one another file imports) is read as before.
- `[file]` has no `schema` key: it is unknown, as any key `[file]` does not know (`master`, `import`, `presets`, `drop`, `vars`, `meta`). A configuration's interfaces are always inferred from its chain. The messages that had a v3 branch name a file's tables as it writes them (`[cfgs.<name>]`, `cfgs.two.name`), and an import's `only` is refused under the name the file wrote; others still say v2's names (`[config]`, `[errand.cfgs.<name>]`) until the v3 model's messages round.
- A configuration can no longer write the folder `compare`: every Run folder is numbered (`NN_<folder>`), so the refusal of one that would is gone.
- `[errand] configuration = "<name>"` names the configuration `heimdall run <file>` runs (`--set errand.configuration=pdf`); `run` is an unknown key of `[errand]`.
- No rename layer: an old key (`[score]`, `legend_statistic`, `title_left`, `normalise` in `[ranking]`, an old metric id or section in a report's `stats`) is refused as the schema refuses any key it does not know, in an errand file, a snapshot, a recipe and a plot document alike. A record's old names are not read and not said ("read old names from the record" is gone).
- A plot document's `[plot]`, `[stats]` and `[ranking]` are checked when it is read, as an errand file's are.
- A v2 key in a v3 table (`event_count`, `sweeps`, `tool`, `baseconfig`, `tags`, …) is an unknown key, found from the schema: v2's table has it and v3's does not. `[run]` is an unknown table and `[errand].project` an unknown key; `--set run.x` reaches `[run]` and is refused so.
- A report section's `top5`, `scoreboard…` or `head-to-head-<n>` is `no section '<name>'`.
- A metric has one id: an id from before the catalogue was renamed (`chi2_z`, `shape`, `roughness`, …) is `no metric '<id>'` wherever it is named.
- A statistics table is format 3 or refused: `statistics.json is format <n>; this Heimdall reads format 3`, hint `heimdall plot <AER> --stats-only measures it again` (a csv with no sidecar is format 1). `heimdall rank` on one says so and exits 2.
- `stats/` is in each set's stamp, so every set is measured again at its next drawing after this round.
- `config.load` has no `strict`: what was refused only in a strict load is refused always.
- `[config]`, `[static]` and `[prelim]` are unknown tables, refused as any unknown table is (`unknown table [static]`, with at most a closeness guess among the tables there are). No message names where their content went.
- No refusal exists only to name a retired form's replacement. `[plot.overlay]`, `[plot.object]`, `[master]`, `[source] project`, a `[tool] formerly`, `{repo}`, an export key (`pythia_cmnd = true`), `explain score`, `backend = "yoda"` and `$HEKIT_*`/`$HEP_*` meet the ordinary error of their kind (unknown table, key, section, placeholder or value), or nothing (a variable no one reads). A plot document's `[source]` is checked: a key it does not know is refused. No hint names `heimdall migrate`; a record with no snapshot says to run its errand file again.
- A command in a work dir probes no old layout: no note for an `output/`, a `logs/`, pages in `plots/<backend>/` or a `hep.toml` above it. `_main` keeps `_ask_keep` and the `expects` warning.
- `heimdall migrate`, `heimdall records`, the `score`, `deck` and `stats` stubs and `setup --project` are gone: argparse refuses each as an unknown command or option. `framework/runner/migrate.py` and the generated `reference/legacy.md` are gone.
- A plot document's `[quantities.<q>]` has `points`, `exclude` and `silent`: the parallel lists (`values`, `tags`, `labels`) are unknown keys. `plotdoc.upgrade` is gone.
- A record file (`points.json`, `provenance.json`, `identity.json`, a plot document's `[source]`) with no `format` is refused: `this record has no format: it was made before records had one`, hint `run it again`. A Run with no `baseline.toml` is named once, to be run again.
- `heimdall plot <A>/<E>/<R>` writes a missing plot document from the Run's snapshot only; a record with no snapshot is refused, hint `run its errand file again: the Run it makes keeps one`.
- The rule (`docs/rules/code.md`): a breaking form is an unknown key, with no rename table and no rewriter in the package; the developer's work dirs are rewritten once, by a script outside it.

## No longer holds

- A file without v3's tables is read as a v2 file, and `[file] schema = 2` keeps one v2; `[file] schema = 3` names the form.
- `[errand] run` names the configuration a file runs.
- A Run recorded with an old name draws as it did; `heimdall migrate` rewrites a file in the old names.
- A retired form is refused naming what replaced it, with `heimdall migrate` as the hint.
- `heimdall records upgrade` gives a record file without a `format` format 1, and records an old Run's baseline; a record without the key reads as format 0.
- A plot document with the parallel lists, or members by place, is rewritten by `migrate --plot-docs`.

## Decisions

- **V402** Scorched earth: an errand file has one form, and a form retired is the schema's unknown key, table or value, with no rename table, no "is now" message and no rewriter in the package. The developer's work dirs were rewritten once, by a script outside it, dry run first.
- **V403** A statistics table of another format is refused, hint `heimdall plot <AER> --stats-only measures it again`: a table is remade from its pages, which is its own way on.
- **V404** A record with no `format`, or no snapshot, is refused with "run it again"; nothing gives an old Run a snapshot, a format or a baseline after the fact.
- **V405** The TLatex label check stays: it checks a value, not a retired name. Its hint is the LaTeX alone.
- **V406** `migrate`, `records`, `score`, `deck`, `stats` and `setup --project` are deleted, not kept as stubs that name their successors.

## Stable pages need

- Nothing: this session's order let the stable pages be changed with the code (errand-file, failures, ranking, layout, tool-contract, environment, housekeeping, runner, run-flow, plot-backends, provenance, plots-statistics).
