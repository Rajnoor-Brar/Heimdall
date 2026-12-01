# 18 Command groups, and the archive

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's requests of 2026-12-01, made in conversation: group the commands by their purpose (the developer's `utils` and `u-` names), then an `archive` command that packs an assignment and clears it, and that can be reinstated. Status: **approved 2026-12-01** (gate 2: every recommendation, "okay to all, implement"). Round: [37](../../implementation/37_command_groups/00_Plan.md), after round 36.

## The request

| # | Asked | Where |
|---|---|---|
| 1 | Group the commands under `utils` and `u-<class>` groups, keeping the daily ones at the top level | [P1](P1_groups.md) |
| 2 | `archive`: pack an assignment's records, library and results (and its configs) as one compressed file in `<work>/archives/`, then clear its records and results; reinstate an archive into the same or another work dir | [P2](P2_archive.md) |
| 3 | `u-lib`, separate from `u-rec` | [P1](P1_groups.md), and P2 for its commands |

## The groups (gate 1, as answered)

| Group | Commands |
|---|---|
| top level | `run`, `runs` (takes in `watch` and `stop`), `status`, `plot`, `show`, `log`, `cluster`, `cd`, `bifrost`, `refresh`, `quit`, `help`, `docs` |
| `utils` | `context`, `tools`, `explain`, `check`, `ls`, `setup`, `recognise`, `build` |
| `u-res` | `stats`, `rank`, `report`, `overlay` |
| `u-rec` | `diff`, `mark`, `reproduce`, `clean` |
| `u-lib` | the library's actions as commands (`list`, `verify`, `prune`, `adopt`), and `archive`, `reinstate` (gate 2 Q1) |
| `u-env` | `stack`, `image`, `where` |

`heimdall u<TAB>` lists `utils`, `u-res`, `u-rec`, `u-lib` and `u-env` together.

## Gate 1 (2026-12-01): the answers

- The groups' names are the ones given above. The base group is `utils`, and each other group is `u-` plus a short word: `res`, `rec`, `lib`, `env`. There is no `-utils` suffix.
- `cd`, `bifrost`, `refresh` and `quit` stay at the top level. `show` and `log` stay at the top level too: they are typed daily.
- The old names stay as **hidden aliases**: each still works and prints one line, such as `now heimdall u-res stats`. They are removed later; the date is gate 2 Q2.
- `u-lib` is a group of its own, apart from `u-rec`.

## Gate 2: open, each with a recommendation

Assumptions stand beside the questions. Correct any that are wrong.

**The groups (P1)**
1. *`u-lib`'s commands.* Recommended: the library's four actions become `u-lib`'s own commands (`heimdall u-lib verify`, not `heimdall u-lib library verify`), with `archive` and `reinstate` beside them. `list` stays `list`, since `ls` is the configs' listing in `utils`.
2. *When the old names go.* The repo has no tags, so "the next release" names no moment. Recommended: a round dated **2027-01-01** removes them. Alternative: when plan 18 closes.
3. *`heimdall help stats`.* Every command's own name is unique across the groups (a rule P1 keeps and a test checks). Recommended: `heimdall help stats` and `heimdall help u-res stats` both work, and a typo's "did you mean" searches every group.
4. *Stable docs.* `docs/stable/` names a moved command 166 times. Stable docs are edited only on your order. Recommended: order it for this plan, as a mechanical respelling only (no other edit).
5. *Folders of one's own utils* (a `utils/<name>/` folder found in Heimdall, Himinbjorg and the work dir, as tool folders are). Recommended: a later plan. Nothing needs it yet, and this plan only regroups.

**The archive (P2)**
6. *The format.* Recommended: **`.tar.gz`**. Every Unix (GNU tar, macOS's bsdtar, BusyBox) opens it with no extra program, and Python's `tarfile` writes it. Alternative: `.tar.zst`, which is smaller and much faster, but needs `zstd` or a recent tar to open outside Heimdall.
7. *What goes in.* Recommended: `records/<A>/` (with its library), `results/<A>/` (with its library), `reports/<A>/` when present, and a copy of `configs/<A>/` and `modules/<A>/` (the sources a point's identity names). Records' `logs/` working folders are left out unless `--with-logs` (`heimdall clean` already counts them as safe to delete). Never `build/` or `.cache/`.
8. *What is cleared.* Recommended: `records/<A>/`, `results/<A>/`, `reports/<A>/` and `.cache/`'s part for A. `configs/<A>/` and `modules/<A>/` stay. Nothing is cleared until the written archive has been read back and checked (see P2).
9. *Reinstating where A is not empty.* Recommended: refused when `records/<A>/` or `results/<A>/` holds anything, saying which. The archive's `configs/<A>/` and `modules/<A>/` are written only where absent. Where present and different, they are left alone, the archive's copies go to `archives/<name>.configs/`, and the command says so. There is no merging.
10. *The command's spelling.* Recommended: `heimdall u-lib archive A [--plan] [--with-logs] [--keep]`, where `--keep` packs without clearing, and `heimdall u-lib reinstate FILE [--into WORKDIR]`. Both print what they would do, then ask for a typed word, unless `--yes`.

## Always / Never

- Always: each command's own name is unique across every group; `args.command` stays that name, so `HANDLERS`, `KEEPS` and every handler are unchanged; the commands' documentation is generated from the parser.
- Always: `archive` checks the file it wrote before it clears anything, and refuses while a job of the assignment runs.
- Never: move `run` (registry entries, `--again`, relaunches and the cluster's job scripts run `heimdall run`); delete `configs/` or `modules/`; overwrite a non-empty `records/<A>/` on reinstating.

## Decision log

- 2026-12-01: gate 1 answered as above. `archive` added mid-plan, and `u-lib` split from `u-rec`.
- 2026-12-01: gate 2 answered with every recommendation (Q1–Q10, and both not-yet-specified points as recommended); the developer ordered the build.

## Progress

- [x] Gate 1 answered.
- [x] Gate 2 answered 2026-12-01: every recommendation.
- [x] Round 37 written for P1 and P2.
