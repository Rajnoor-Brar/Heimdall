---
id: live-assignment
summary: an errand's assignment names where its Runs go, not where its file is; left out, it is the file's folder under configs/
affects: errand-file, paths, layout
issue: I-201
---

# An assignment apart from its folder (live)

## Now holds

- `[errand].assignment` is optional. Left out, it is the folder the file is in under `configs/` (`config._errand_table`). A file elsewhere (`./c.toml`) with none is refused, "[errand] needs 'assignment'", its hint "a file outside configs/<folder>/ names its assignment".
- Any other name is allowed: a file in `configs/x/` may name `assignment = "y"`. The assignment names `records/<A>/`, `results/<A>/`, `build/<A>/` and the library's place; the folder names only where the file is. Its bare `card`, `import`, `master`, `filters` and `style_file` names stay beside it (`paths.BESIDE`, every errand file passing its `folder`).
- `heimdall ls <X>` lists `configs/<X>/`. A file whose assignment is not its folder says `assignment <A>` on its line; `--json` has an `assignment` column.
- `config.load` checks a file of `configs/` against the files of the same assignment in its other folders (`_same_assignment`): two whose configurations would write one Run folder are refused, as an import's are (V100).

## No longer holds

- "[errand].assignment is 'y' but the file is in configs/x/ … they must match": refused at every load.
- `assignment` was required.

## Decisions

- **V448** The assignment names what an errand makes (records, results, builds, library entries); the folder names where its file is. A study's files may be grouped by subject while their Runs stay in one assignment.

## Stable pages need

- `errand-file`: `assignment`'s default and freedom.
- `paths`: the bare names beside the file, never `configs/<A>/` for an errand file.
- `layout`: `configs/<folder>/` against `records/<A>/`.
