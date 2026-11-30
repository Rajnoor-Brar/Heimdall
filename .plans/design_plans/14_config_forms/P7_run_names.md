# P7 · A Run's folder named by its fixed values (suggestion 5)

## Wanted

A Run's **appendixes**, `prefix` and `suffix` (the official umbrella term): lists of quantities whose tags name the Run's folder, `<prefix tags>_<folder>_<suffix tags>`. `serial` and `events` are honorary quantities.

- The defaults are `prefix = ["serial"]`, and `suffix = ["events"]` when `events` is a list. These give today's `NN_<folder>` and `NN_<folder>_<count>`.
- `prefix = []`, `suffix = ["serial", "events"]` gives `<folder>_NN_<count>`. Order matters.

## Context

- **The folder:** `tools_point.location` and `run_dir` (`tools_point.py:184-192`) build `NN_<folder>`. An `events` list expands one configuration per count, keyed `<name>_<count>` with folder `<folder>_<count>` (`config_model.py:61-62`).
- **Five parsers read the serial from the folder's front:**
  - `serials_taken` (`tools_point.py:199`);
  - `house_clean.py:43`;
  - `session_plan.py:183`;
  - `runs_recorder.py:130`;
  - `plotdoc.run_label` (`:686`).
- **Two count tags** disagree past three significant digits: `count_name` (`config_model.py:37`) and `count_tag` (`plotdoc.py:698`).
- **Across Runs, fixed values already meet by tag.** A member's values include the Run's fixed ones (`plot_data.recorded`, `:200`), so `[plot.across]` can page by a quantity fixed differently in two Runs today. Item 5's "a run as a point" is then mostly its name.

## Decision (Q9)

| | Form | For | Against |
|---|---|---|---|
| A | **names only** (recommended; taken 2026-11-30) | small; the across plots already treat fixed values as axes | a Run per value is still a configuration per value |
| B | also a Run axis: a configuration's `fixed = { pdf = ["a", "b"] }` makes one Run per value, as an `events` list does | the "run as a point" in full | a second sweep dimension beside P5's grammar; an idea issue first (not built) |

**Rules (Q9, answered 2026-11-30):**

- **A quantity is in one appendix or in neither, never both** (the developer's NAND). Named in both, it goes in `suffix`. So a configuration's `suffix = ["serial", "events"]` moves the serial to the end over the default `prefix = ["serial"]`, with no need to write `prefix = []`. `--plan` says which one wins only when the configuration itself names the quantity in both; an `[errand]` default overridden is no news.
- **`serial` is optional, like any other quantity.** It is left out of the name when `prefix = []` is set and `suffix` does not name it. Such a configuration has **one Run folder**, and behaves as a set serial does:
  - the folder is the developer's;
  - auto-serial never numbers a new one;
  - a run that would overwrite points made from other inputs is refused, with the hint to name `serial` in an appendix, unless `--rerun` or `--overwrite` says so.

  No serial is recorded, and `run_label` already names such a Run by its folder alone.
- A quantity that varies in the configuration is skipped, and `--plan` says so. Refusing it would break an `[errand]`-level list inherited by a configuration that sweeps it.
- The keys go in `[errand]` (inherited) and `[cfgs.*]`.
- **The serial is read from the record**: provenance and points.json already know it. The five parsers stop parsing names. `serials_taken` lists folders by the configuration's name pattern, built from its own appendixes.
- **Two configurations writing one folder** are refused as now (`config._shared_folders`). With appendixes, the clash is checked on the built names, so `suffix = ["pdf"]` in two configurations fixing other pdfs is no clash.
- **One count tag**, `count_name`. The across `@events` tag takes it. Check first that no written document holds a tag the change would alter. Counts are round in every work dir, but the phase counts them (read only).
- **The word:** "appendixes" goes in the glossary, and the reference's text for both keys uses it.

## Check

`tests/runner/test_paths*.py`, `test_serials*.py`, `test_plotdoc*.py`, `test_house*.py`.

- The defaults give today's folders for a fixture with and without an `events` list.
- `prefix = [], suffix = ["serial", "pdf"]` gives `<folder>_NN_<pdf tag>`, and auto-serial finds it again.
- A varying `pdf` in `suffix` is skipped and said.
- `serial` in both appendixes goes in `suffix`.
- `prefix = []` with no `serial` in `suffix` writes `<folder>`. A second run of another baseline is refused with the hint, and with `--overwrite` it replaces the points.
