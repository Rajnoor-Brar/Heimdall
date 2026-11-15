# 09 · The points library by default; merging parked

Stage 2, design plan. Source: audit [01 §1b, §1d](../../Audit/01_Defaults_Config_Libraries.md), answered 2026-11-13 (Q1.4, Q1.6, Q1.7), refined by G7 and G8. **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## Vetting

**1b `library = true` by default.**
- **Useful: high for new studies.** A point another errand already made is linked, not run again. The developer's own study turns it on already, by hand.
- **The hazard the audit found is confirmed** (`cli.py:509`, `library.py:85-99`): with the default flipped, every point of an existing Run becomes a library point, and `link_into` refuses a non-empty folder of the Run's own. So every older Run's next `heimdall run` would stop until `heimdall library adopt`. Q1.4's answer removes it: **a point with a non-empty folder of its own stays the Run's own.**
- **What the user meets:**
  - A Run's folder copied on its own has dangling links (`../../../library/<key16>`). The guide says `cp -rL`.
  - `--rerun` of a pooled point replaces it for every Run that links it. G8: `--plan` and the run's start line name those Runs.
  - On a cluster, the entry's `flock` may not hold across nodes on Lustre's `localflock` or old NFS (I-87). `heimdall cluster` says so once.
- **Cost: S in code, M in tests.** The fixtures assume a point's folder is a folder.
- **Verdict: build.**

**1d merging and importing libraries.**
- **Useful: low, now shown (C3).** A key hashes each tool's `argv`, which holds `{work}/configs/<A>/<card>` (read today in a real study's library entry), and each tool's `exe` sha256. So:
  - two Assignments' libraries never share a key, and merging them (1d a) pools nothing;
  - another machine's library never shares a key (other builds);
  - only another work dir **on this machine, with the same Assignment name and the same builds**, can share keys (1d b).
- **Cost: M** (six conflict cases, a dry run, the lock, index lines that say where an entry came from).
- **Verdict: park (G7).** One `idea` issue records this evidence and the audit's conflict table, to be planned when a case that pools is shown.

## Decisions taken

| Id | Decision |
|---|---|
| Q1.4 | **A point with a non-empty folder of its own stays the Run's own** under `library = true`; nothing is rewritten; `adopt` joins it when the developer chooses |
| Q1.6, Q1.7 | (for 1d, parked) merge by copying into one Assignment's library; on a conflict the target's entry stays, exit 1 |
| G7 | 1d is parked as an `idea` issue |
| G8 | `--plan` and the run's start line name the other Runs a `--rerun` of a pooled point changes; nothing is refused |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| Where the own-folder rule sits | at plan time, in `_planned_points` (`cli.py:509`): a point whose own folder holds anything is not given a library key | then `link_into`'s refusal is never reached for it, and the plan says what will happen |
| Telling the user | one line a run: `N point(s) of this Run are its own, not pooled: heimdall library adopt <A>/<E>/<R> pools them` | the developer sees it, and nothing moves by itself |
| The fixtures | the fixture configs whose tests assert a folder's shape set `library = false`; the library's own tests cover the default | the smallest fixture change that keeps each test's meaning |
| `heimdall cluster` | one line at submission, naming the guide's section on locks | "say what it does" (audit 1b, assumptions) |

## Not yet specified

- None.

## Always / Never

- **Always:** no file of an existing Run is moved or rewritten by the flip; a library key is the point's identity, unchanged.
- **Never:** an automatic `adopt`; a change to what a key hashes (that would rerun every point: ask first).

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | the own-folder rule | an existing Run with own folders, under `library = true`, plans and runs as before, with the one line | none | S |
| P2 | the default flipped; fixtures pinned where needed | a new errand pools with no key written; the suite passes | P1 | S–M |
| P3 | G8's `--rerun` notice; the cluster's line; the guide's copying note | `--rerun --plan` names the other Runs; the guide says `cp -rL` | P2 | S |

## Progress

| Phase | Status |
|---|---|
| P1–P3 | not started |
