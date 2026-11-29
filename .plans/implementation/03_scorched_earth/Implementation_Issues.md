# Round 03: implementation issues

## P1.2: work dir 3 is not written
2026-11-27. Four of the files the rewrite would change have uncommitted changes in work dir 3's git: its `Makefile` and three of its configurations (`--write` printed `BLOCKED`). By the index's assumption 2 that work dir is not written. The three errand files are unreadable today anyway (not TOML, or a `[schema]` form older than migrate's), so after this round they stay unreadable. What unblocks it: the developer commits or sets aside those changes, then `rewrite.py --dry-run --work <it>` and `--write --work <it>`, before P5 deletes migrate.py. It blocks nothing else: P2–P6 go on.

## P1.2: work dir 1's check is not clean, before and after
2026-11-27. 16 errand files fail `heimdall check` in work dir 1, none of them written by the rewrite. They are the study's own: 12 cannot be read by today's code (an assignment not matching its folder, an import fragment, a value not in its quantity), and 4 name a pdf tag their quantity does not have. Output: `~/Himinbjorg/forge/scratch/03/check-1.txt`. Not fixed here: work dirs are the developer's.

## P2.1: tests/reference/v2_configs/ is not deleted
2026-11-27. N1 (answered yes, 2026-11-16) deletes it. The session's permission check refused `git rm -r tests/reference/v2_configs`. No test reads it after P2.1 (`grep -rn v2_configs tests framework` prints nothing). The developer deletes it, or tells the session to: `git rm -r tests/reference/v2_configs`.

## P2.2: a points-only run of a numbered configuration leaves a Run the next run does not find
2026-11-27. With no `serial`, the runner numbers a Run by its recorded baseline (`serials.choose`), and `config/baseline.toml` is written with the snapshot, which `cli` skips when the stages are only `points` (`cli.py`, `stages != {"points"}`: the cluster's finish job writes it). So `heimdall run P/c --stages points` writes `01_three` with no baseline, and the next `heimdall run P/c` numbers `02_three`. Found when test_cluster's file became v3 (v2's label folder hid it); the cluster's own jobs pass `--into`, so a submission is not affected. test_cluster now sets `serial = 1`. Touches `serials.choose` or the snapshot's stage gate; not this round's to change.

## P2.3: the stable errand-file page's example no longer loads
2026-11-27. `docs/stable/guide/errand-file.md:16` writes `run        = "pdf"` in `[errand]`; after P2.3 that is an unknown key, and `tests/runner/test_docs.py::test_every_toml_block_parses_and_a_whole_errand_loads[stable/guide/errand-file.md]` fails: `unknown key 'run'`, where `…/configs/Demo/_example.toml: [errand]`. Stable pages are not edited without the developer's order, so the line waits for it; the live doc's Stable pages need names the change (`configuration = "pdf"`). The fast suite has this one failure until then. The generated `docs/client/CONTEXT.md` takes the example from the page, so it changes with it.

## P2.4: the write waits at the pause
2026-11-27. The dry run lists 137 files that P1's report did not list. 136 are snapshots whose digests follow from listed files; the other is work dir 3's errand file, which P1 could not read. The plan stops on any such file. Separately, 23 files of work dir 1 and 2 of work dir 3 are uncommitted in their git (`forge/scratch/03/p24-blocks.txt`), and the write refuses those, as P1's did. Each needs the developer: the word for the 137, and the uncommitted files committed or a word to write over them.

## P3.1: three of work dir 1's plot documents are refused now
2026-11-27. `plotdoc.load` checks a document's `[plot]` as an errand file's. Three of work dir 1's 206 documents fail: one has `backend = "yoda"` (retired), two have a style key `color` (the key is `colour`). They no longer draw until rewritten (a run of their configuration writes them again). They are the developer's files: not touched.
