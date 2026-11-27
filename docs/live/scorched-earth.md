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
- `[config]`, `[static]` and `[prelim]` are unknown tables, refused as any unknown table is (`unknown table [static]`, with at most a closeness guess among the tables there are). No message names where their content went.

## No longer holds

- A file without v3's tables is read as a v2 file, and `[file] schema = 2` keeps one v2; `[file] schema = 3` names the form.
- `[errand] run` names the configuration a file runs.

## Stable pages need

- errand-file: nothing said v2 was read; its example's `run        = "pdf"` line becomes `configuration = "pdf"` (the generated CONTEXT.md takes it from there). housekeeping's `migrate --v3` line and decision V130 go with `migrate` (this round's P5).
