# 09 · Design spec

## Today, in the code

- `_planned_points` (`cli.py:503-512`): `if configuration.library or library.linked(plan): plan.library = library.key(plan)`.
- At the run's start each library point is linked (`cli.py:1544`), and `link_into` (`library.py:85-105`) replaces an empty own folder and refuses a non-empty one, naming `adopt`.
- `[errand.library]`: `bool|str`, choices `true`, `false`, `"only"`, default `false`, inherited by configurations (`framework/schema/run.toml:166-172`).
- `library.links(assignment)` (`library.py:165`): every link into the library, by entry, with its Run.
- The key (`library.key`, `:41`) is the sha256 of the point's identity parts. A real study's entry holds `tools[0].argv[2] = {work}/configs/<A>/<card>`: the Assignment's path is in the key (C3).

## P1 · The own-folder rule

In `_planned_points`, a point is pooled when:
```python
(configuration.library and not library.own_folder(plan)) or library.linked(plan)
```
`library.own_folder(plan)` is True when `plan.folders.points / plan.point.name`, or the point's results folder, is a real folder (not a link) holding anything. It is the mirror of `linked`.

The run's start counts the points that are their own while `configuration.library` is on, and prints the line of [Functional](Functional.md) §2 once. `--plan` prints it too.

`link_into`'s refusal stays for the case it still guards: a folder that fills between the plan and the link (another session). That is rare, and it names `adopt`.

## P2 · The default

- `[errand.library] default = true` in the schema, and its note rewritten: pooled by default; an existing Run's own folders stay its own.
- **Tests.** Every test that asserts a point's folder is a folder is listed (`grep -rln "points/" tests/`), and its fixture config sets `library = false`. The library's tests (`test_library.py`, `test_library_share.py`, `test_library_key.py`) cover the default.
- **I-135** (three fixtures' keys hold an absolute cache path, so they never pool across checkouts) does not block this. It is said in the live doc.

## P3 · The `--rerun` notice, the cluster's line, the guide

- In the plan's listing, and at the run's start: for each library point the rerun replaces, the other Runs that link it, from `library.links(assignment)[key16]`, less this Run.
- `heimdall cluster`: when any configuration pools, one line at submission.
- `docs/stable/guide/outputs.md` is a stable page: it is not edited (stable docs only on the developer's order). The live doc's **Stable pages need** says the `cp -rL` sentence belongs there, and in the guide's housekeeping page for the lock.

## The parked issue (1d)

At the close, `.plans/Issues.md` gains an `idea` issue: "Library merge and import". It holds the evidence of C3, the audit's conflict table (01 §1d), the proposed commands, and the one case that could pool: another work dir on this machine with the same Assignment name and the same builds. Its "done when" is a probe showing a shared key between two real libraries before any design.
