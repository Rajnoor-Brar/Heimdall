---
id: live-appendixes
summary: a Run's folder is <prefix tags>_<folder>_<suffix tags>: prefix and suffix name quantities, serial and events; unset, NN_<folder> as before
affects: errand-file, outputs, run-flow, glossary
issue: I-201
---

# A Run's folder named by its appendixes (live)

## Now holds

- **The appendixes**, `prefix` and `suffix` (in `[errand]`, inherited, and in `[cfgs.<name>]`), are lists of names whose tags name a Run's folder: `<prefix tags>_<folder>_<suffix tags>`, joined by `_` (`config_model.name_of`; `tools_point.run_dir` builds the path with it).
  - A name is a quantity of the file, whose fixed value's tag is appended, or one of two honorary names: `serial` (the Run's `NN`) and `events` (its count, as a folder tags it: `10k`).
  - Unset: `prefix = ["serial"]`, and `suffix = ["events"]` for a configuration whose `events` is a list. Every folder is named as before the appendixes: `NN_<folder>`, `NN_<folder>_<count>`.
- **An events list's configuration keeps its `folder` bare** (`folder = "pdf"`, its count in the suffix); its key stays `<name>_<count>`.
- **A name in both** is the suffix's. `--plan` says so (`note: <name> is in both prefix and suffix: it names the folder's end`) only when the configuration's own table names it in both.
- **A quantity the configuration varies** is left out, and `--plan` says `note: <q> varies here: left out of the folder's name`.
- **Refused:** a name that is not a quantity, `serial` or `events` (with the nearest name), and a quantity with no tag here (neither fixed nor varied).
- **Two configurations of a file share no folder:** the check compares the built names, the runner's serial taken as any number. So `suffix = ["pdf"]` in two configurations of one folder fixing other pdfs is no clash.
- **The serial's place is a pattern** (`config_model.name_pattern`: every other tag literal, the serial two digits or more). Auto-serial reads the numbers taken by it, and a whole clean keeps the logs of a Run of the same pattern with another number. So `prefix = [], suffix = ["serial", "pdf"]` makes `<folder>_01_<pdf tag>`; the same baseline runs there again, and another takes `<folder>_02_<pdf tag>`.
- **A configuration no serial names** (`serial` in neither appendix, `Configuration.numbered` false) has one Run: its folder is `<folder>` with its other tags, and the runner numbers nothing (`serial_auto` false). A changed baseline there is refused, as a set serial's is, its hint naming `prefix = ["serial"]`; `--overwrite` replaces the points, `--rerun` reruns them, and `--new-serial` is refused. Readers take its one folder.
- Labels a person reads (the run registry's, a Run document's `[source].label`, the serial's lines and offer) are the built name, without the serial where it is not the point (`config_model.label_of`).
- **The serial is read from the record:** points.json (beside `run`) and the `run started` event carry `serial`. The run registry, a Run document's `[source].serial` (so `plotdoc.run_label`) and `--plan`'s head read it there, and an older record without the field is read by its folder's leading digits, as before.
- **The folder's name is recorded** (`folder`): points.json and the `run started` event carry it, so a reader names the Run's folder without building it again (doc:live-records).
- **One count tag:** an `@events` axis and a report tag a count as a folder does (`config_model.count_name`: 1234 → `1.23k`).
- The appendixes are location, never identity: no point's identity or seed changes.

## No longer holds

- A Run's folder always `NN_<folder>`, and an events list's configuration's `folder` being `<name>_<count>`.

## Decisions

- **V457** A Run's folder is `<prefix tags>_<folder>_<suffix tags>`, built in one place (`config_model.name_of`, below `tools_point` so the config's own clash check can call it); `configuration.folder` is the bare label, an events list's count the default suffix's tag (Q9 as amended, form A: folder names alone, no Run axis). Off the plan: the round named `tools_point.name_of`; the import rank put it in `config_model`, which `tools_point` imports.
- **V458** A configuration that names no serial has one Run, and behaves as a set serial does: a changed baseline is refused there, unless `--overwrite` or `--rerun` says otherwise.
- **V459** The serial is read from the record (points.json, the `run started` event, a Run document's `[source]`), the folder's digits only for a record older than the field; a record is never rewritten.

## Stable pages need

- `errand-file`: the serial section gains the appendixes.
- `outputs`: the folder layout.
- `run-flow`: auto-serial, by the folder's pattern.
- `glossary`: the entry "appendixes".
