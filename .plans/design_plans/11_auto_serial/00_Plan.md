# 11 · The runner's own serial: a Run is its baseline

Stage 2, design plan. Source: the developer, 2026-11-14, not in the audit; rule given the same day (S6, `auto_mode`). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)). Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## The developer's rule (2026-11-14)

With no serial set, for a configuration `<A>/<E>/NN_<label>`:
- **Its baseline** is what its tools are given, without the swept quantities: each tool's executable, base cards, options and flags, the fixed (static) quantities' values, events, threads, the seed rule, the chain. A swept quantity counts by its name only, never by its values.
- **The baseline matches an existing Run of that label:** the run goes into it, and its complete points are skipped, with one line naming the Run.
- **It matches none:** a new serial, by `serial.auto_mode`:
  - `"append_last"`: the last serial + 1 (today's new number);
  - `"occupy_first"`: the first free serial above zero (01, then any gap).

## Today, in the code

`cli._numbered` (`cli.py:515-538`) decides by **point identities**: it plans every point once per existing folder, newest first, and takes the first folder where no planned point clashes with a recorded one and one is complete; else the newest when nothing in it was made; else max + 1. So today:
- a change to one value's card lines (a swept quantity) moves the whole configuration to a new folder; under the rule above it does not;
- a match needs a complete point, and the cost is a full plan per folder.

## Findings, checked

| # | Finding | Evidence | Under the new rule |
|---|---|---|---|
| 1 | Readers (`heimdall plot <config>`, `rank`, a compare figure's `"<config>:<cfg>"`) take the **highest** serial (`cli.py:2082-2085`, `plotdoc.py:94-95`), not the folder the run uses | code | fixed: readers match the baseline too |
| 2 | Folders of another config file with the same `[errand] name` and label are counted. A real study's work dir holds a configuration with 13 serials, the newest made by a second config file | read-only listing | the baseline decides, not the file (S2) |
| 3 | `results.load` / `results.manifest` look in `<E>/<label>/`, where nothing is | probe in `forge/scratch/` | fixed: it matches the baseline |
| 4 | A real run never says which Run it went into or why; only `--plan` does (`cli.py:677`) | code | one line on a match (S6); the rest is `--why`'s (S3: not by default) |
| 5 | Planning per folder costs a full plan of every point, once per folder | code | gone: one fingerprint, compared with each Run's recorded one |
| 6 | **A Run does not own the record of what its points were given.** `identity.json` is written only when a point completes (`record.py:91-98`), and for a pooled point it is in the library entry (`record_dir`, `record.py:268-271`). So `heimdall diff` (`diffcmd.py:98`) cannot compare a failed or unrun point, and follows links into the library for the rest | code | fixed by S9: `config/` (baseline, and a folder a point), written before any point runs |

## Decisions

Answered 2026-11-14:

| Id | Decision |
|---|---|
| S3 | **Not by default.** A run prints only the one line of S6 on a match. What differs from the nearest Run is `heimdall run <config> --why`'s |
| S6 | The rule above |
| S8 | `auto_mode` defaults to `"append_last"`, inherited by configurations, which may set their own |
| S9 | **Changed: a Run records what it was given, itself.** Before any point runs, the Run writes into `records/<A>/<E>/<R>/config/` its baseline and, point by point, its varied inputs and its final inputs. Comparing Runs (the match, readers, `diff`, `--why`) reads only those records, never the library |
| S10 | The run goes into the matching Run, and each complete point says what it says today: `── point 11/480: <name>: complete, skipped (--rerun to run it again)` |
| S1 | Readers take the Run whose baseline matches the config now; else this file's last Run, with one line |
| S2 | A match is by baseline alone, whichever config file made the Run |
| S4 | Nothing is carried over beyond 09's library links |
| S5 | `heimdall clean` keeps the `logs/` of older serials of a planned label |
| S7 | **A point whose own inputs changed inside a matching Run replaces its old self, in place.** Pooled: the Run's link to the old library entry is removed and the new point is linked; the old entry stays in the library. In the Run's own folder: the old point is overwritten. `--plan` lists them; nothing is refused |
| S13 | **A matching Run with other points asks first.** When the config has points the Run lacks, or the Run has points the config lacks, the run asks: `o` overwrite (remove the unwanted, append the new), `n` a new serial by `auto_mode`, `q` do not run. It asks for more points alone too |
| S14 | **Overwrite removes the unwanted points from the Run, and every mention of them in its records.** Pooled: the link is removed, and the point's entries in the Run's `points.json`, `config/<point>/` and drawings' inputs go; the library entry stays. Own folder: its records, results and logs are deleted too |
| S15 | **The question is answered before anything starts or detaches.** The config is processed and the question asked by the command typed; only then does the run go to its worker, `--detach` included, carrying the answer |
| S16 | **No terminal:** the answer defaults to a new serial (`n`); `--overwrite` asks for the other |
| S17 | **A queued run is configured before it is queued**, its question asked then; at its turn it executes what was configured ([12](../12_phases/00_Plan.md)) |
| S18 | **A sweep of runs is configured whole,** every question asked, then set up for execution ([12](../12_phases/00_Plan.md)) |
| S11 | **The developer's layout:** a folder a point, `config/<point>/` (its `point.toml`, and each tool's final card and config as files); the processed baseline in `config/` itself (`baseline.toml`, and each tool's merged base card, `<tag>.base.<ext>`) |
| S12 | Runs made before this change gain these records from `heimdall records upgrade`, run by the developer per work dir. Until then they match nothing, and say so. Today's identity-per-folder rule is removed |
| — | `[errand] serial` takes `{ auto_mode = "append_last" \| "occupy_first" }` beside an integer |

## Vetting

| Change | Usefulness | Cost | Verdict |
|---|---|---|---|
| The baseline fingerprint, recorded in each Run's `config/baseline.toml` | high: one rule for run and readers, no plan per folder | M: a function over the configuration, before points | **build** |
| The Run's own record in `config/` (S9, S11) | high: Runs compare by their records alone; `diff` sees failed points | M: one writer at plan time, one upgrade step | **build** |
| `auto_mode` | medium: `occupy_first` reuses numbers after a Run is deleted | XS | **build** |
| Readers by baseline (S1) | high (#1, #3) | S once the fingerprint exists | **build** |
| The match line (S6) | medium | XS | **build** |
| Carrying unchanged points to a new Run | low under the new rule | M–L | **don't** (S4) |
| `clean` sparing older serials' logs (S5) | low-medium | XS | **build** |

## Order and milestones

After 02, before 03 (wrong Runs are drawn silently). 09 makes the `@generator` exception of S4 free.

| Phase | What | Check | ⏸ |
|---|---|---|---|
| P1 | `serials.baseline(errand, configuration)`: the fingerprint and its parts | two configs differing only in a swept value's card give one fingerprint; a base card edit gives two | ⏸ show the developer the parts list of a real config (in scratch) |
| P2 | The Run's own record, `config/` (baseline, and a folder a point) (S9, S11): baseline, varied and final inputs a point, written before any point runs | two Runs' `config/` folders diff by `diff -r` alone, a failed point included | ⏸ show the developer one point's file from a real config (in scratch) |
| P3 | `serials.choose` (match, else `auto_mode`); S7 | the rule's table in Functional §2 | |
| P3a | The question (S13–S18): asked in configuration ([12](../12_phases/00_Plan.md)), before the worker | a TTY test answers each key; a pipe without a flag is refused | ⏸ show the developer the prompt on a real config (in scratch) |
| P3b | `heimdall records upgrade` writes the `config/` records of old Runs (S12) | a fixture Run made before the change is matched after it | |
| P4 | Readers (S1); `diff` and `--why` read the Run's `config/` records | `plot`, `rank`, `results.load` take the matching Run; `diff` compares a failed point | |
| P5 | `clean` (S5) | an older serial keeps its logs | |

## Always / Never

- **Never** change what a point's identity hashes. The fingerprint is a new, separate hash; when a point reruns is unchanged (S7 reruns a point whose identity changed, as today's skip rule does).
- **Never** write into a real work dir; probes copy into `forge/scratch/`.
- A set `serial` (an integer) is untouched: refused on a changed configuration, as today (`cli.py:553-563`).

## Progress

| Item | Status |
|---|---|
| findings 1–5 | checked 2026-11-14 |
| S1–S18, `auto_mode` | answered 2026-11-14 |
