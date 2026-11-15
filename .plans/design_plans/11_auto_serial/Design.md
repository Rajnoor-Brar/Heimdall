# 11 · Design spec

## P1 · `runner/serials.py`: the baseline · closed 1.1

```python
def baseline_parts(errand, configuration) -> dict   # the table of Functional §3, as plain values
def baseline(errand, configuration) -> str          # sha256 of baseline_parts, json with sorted keys
```
- **Built from the configuration, before any point.** It reads what `tools.plan_point` reads before it applies a point's values (`tools.py:917-951`: the chain before `_resolve_chain`, `qmod.static_values`, each tool table), never `point.choice`.
- **A tool's part:** `{tool, exe_sha256, base_cards: [text], options, flags}`. The base cards are `step.card_base`'s files (`tools.py:1211`), read as text. Options and flags are the tool table's, with `@quantity` left as written. The executable's sha256 is `sha256_file(exe)`, as identity takes it (`tools.py:1138`), cached by path and mtime.
- **A chain chosen by a quantity** (`@generator`): every tool any value can choose is in the parts, by tag. The quantity's values are not.
- **Not a point's identity:** nothing in `record.identity_parts` changes, and no point reruns for this.
- **Check:** in scratch, a config and its copy with a swept value's card line changed give one fingerprint; a base card's line changed gives two; a `[plot]` change gives one.

## P2 · The Run's own record, in `config/` · closed 2.2

- **Written by `record.write_given(errand, configuration, plans)`** in `cli.run_configuration` after the plans are final (seeds assigned, `tools.finalise`, `cli.py:487-490`), before the manifest and before any library link (`cli.py:1544`, `:1661`).
  - `baseline.toml` from `serials.baseline_parts`;
  - `<tag>.base.<ext>`: `cards.write(cards.merge(<base cards>), rules)`, the same merge `tools.py:1224-1230` does, without the point's card;
  - a point's folder: `point.toml` from its `PointPlan` (`point.choice`, `values`; each tool's lines and options from its quantities, through the consumer table, `qmod.consumer_table`; the rest of `identity_parts(plan)` but the card); each tool's final card is `step.card_combined` copied, its config `step.config_path` copied.
- **Inside the snapshot's swap.** `write_snapshot` builds `config/` in a staging folder and swaps it in whole (`record.py:739`). `write_given` writes into that staging folder before the swap, so `config/` is one consistent set; a point folder whose identity is unchanged is copied from the old `config/`, not rewritten.
- **Clashes:** a point label equal to the Assignment, `snapshot`, `baseline` or `<tag>.base` is refused by `sweep.points`' existing check of names (the implementer finds it by grep of the duplicate-name refusal).
- **`diffcmd`** (`diffcmd.py:98-130`) reads `config/<point>/` in place of `points/<name>/identity.json`, and falls back to it for a Run without them.

## P3 · Choosing · closed 3.1 (S12: 3.2)

**`serials.choose(errand, configuration)`**, replacing `cli._numbered` (`cli.py:515-538`) and needing no plan:
1. the newest Run whose `config/baseline.toml` sha equals `baseline(...)`;
2. else a new number: `append_last` = max + 1 over every folder; `occupy_first` = the least n ≥ 1 not taken in records/ or results/.
It sets `configuration.serial` and `serial_note`, printed at the run's start by `bus.say` and by `--plan`.

**S7:** after planning, a point whose identity differs from its `config/<point>/point.toml` is stale, and runs as a stale point does today. Pooled: `library.link_into` replaces the Run's link with one to the new entry (a link is replaced, never its target). Own folder (`library.own_folder`, 09's P1): its records, results and logs are removed before it runs, as `--rerun` removes them. Its `config/<point>/` is rewritten. The line of Functional §2 counts both.

**S12:** `heimdall records upgrade` gains a step: for each Run without `config/baseline.toml`, its `baseline.toml` from the snapshot's config (loaded as `heimdall run <A>/<E>/<R>` loads it) and its points' files from `points.json` and each `identity.json` reachable. A point with neither is left out and counted.

**Config:** `serial` accepts `int | table` in `framework/schema/run.toml` (`[errand.serial]`, `[cfgs.serial]`); `config.py:1431-1432` reads `serial_auto` as "not an integer" and adds `serial_mode`.

## P3a · The question

- **Where:** `cmd_run` (`cli.py:930-941`), before `queue_run`, `background` and `queue_sweep`, and before the in-process path: `serials.approve(args, errand, keys)`. For each configuration: `serials.choose`, then the Run's point names (its `config/<point>/` folders, else its `points.json`) against `sweep.points(errand, configuration)`' names. No tool is planned.
- **Asked** with `input()` on a TTY (as `heimdall clean` asks, `cli.py:2753`), one configuration after another (S18). The answer is appended to the argv the worker gets (`--overwrite` / `--new-serial`), with `--serial-seen <sha of the Run's point names>`, which the worker compares before acting (S15).
- **Overwrite** (S14): `serials.remove_points(folders, names)`: for each, `library.unlink` or `shutil.rmtree` of its records, results and logs; its `config/<name>/`; and `points.json` is rewritten without it, before the run. The plot documents and `statistics/` are remade by the run's plot stage, as a dropped point is today (`cli.py:1664-1670`, whose note then has nothing left to say).
- **Flags:** `--overwrite`, `--new-serial` on `heimdall run` (help: "answers the question a Run with other points asks"); refused together, and refused with a set integer `serial`.
- **Queued and swept** (S17, S18): the question is part of 12's `configure()`; at its turn a queued run executes what was configured. With no TTY, the answer is `n` (S16).

## P4 · Readers

`cmd_plot` (`cli.py:2082-2085`), `plotdoc.sibling` (`plotdoc.py:94-95`), `results.manifest` and `results.runs` (`results.py:57`), and each other caller the grep of `serials_taken` and `run_dir(` finds, call `serials.resolve(errand, configuration)`: the matching Run, else this file's last (the snapshot's `config` equal to `record.config_name(errand)`, the latest `written`), else none. `results` computes the baseline; when a tool's executable is missing, it takes `exe_sha256` from the newest Run's `config/baseline.toml` for that tag, and says nothing.

`--why`: when no Run matches, the nearest by number of differing parts of `baseline.toml`, and their names.

## P5 · `clean`

`house.clean_targets` (`house.py:1164-1169`): a folder whose name is `NN_<label>` for a planned configuration's label under the same `<A>/<E>` keeps its `logs/`.

## Live doc

`docs/live/auto-serial.md` (Stable pages need: `errand-file`, `results-python`, `housekeeping`, `identity` (a note that the baseline is not an identity)). The schema notes of `serial` and regenerated `docs/reference/`.
