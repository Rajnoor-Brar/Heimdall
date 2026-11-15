# 01 · Run references, and `queued-to` in a file

Stage 2, design plan. Source: audit [02 §2e](../../Audit/02_Plot_Command.md) and [10](../../Audit/10_Queue_To.md), answered 2026-11-13 (Q2.6, Q10.1, Q10.5). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

The specs: [Functional](Functional.md) (what the user types and sees) · [Design](Design.md) (how it works inside) · [Implementation](Implementation.md) (the steps, files and checks).

## Vetting

- **Useful: high.** The guess the prompt asked to remove is real, and worse than the audit found (C2): `entry_of` falls back to **any substring** of an id (`cli.py:2309-2310`). An id begins with its date, so `heimdall runs --forget 1114` forgets the one run whose id contains `1114`, if exactly one does. A destructive option acting on a guess is a correctness defect, not a matter of style.
- **What the user meets:** one rule, read from the form of what is typed alone. `heimdall watch 2` follows `[2]`, which it does not do today. A run is never named by accident.
- **Cost: S.** One resolver replaces `entry_of`. Eight options are rewired to it. Two positionals learn the form.
- **`queued-to` in a file: useful, medium.** It is the existing option, allowed in `[heimdall.run]`. Cost S: one list loses an entry, plus two rules (a relaunch ignores the key; a look passes over it). The hazard that stays: a live index names a different run each time the file runs. The developer chose this knowing it (audit 10, "The caveat that stays"). Q10.5's refusal keeps the damage small.
- **Verdict: build, first.** 03's plot jobs use the same references.

## Decisions taken (from the audit's gate)

| Id | Decision |
|---|---|
| Q2.6 | **A reference is read by its form alone.** Digits are the live `[N]`, with no fallback. `pid:N` or `p:N` is a process. `id:<text>`, or any text holding a letter or a dash, is an id, whole or its tail |
| Q10.1 | **`[heimdall.run] queued-to = N`** is the existing option, allowed in a file. `queued_to` leaves `NOT_PREFERENCES`; the other targets stay refused |
| Q10.5 | **A `queued-to` naming no live run is refused,** naming the key and `--set heimdall.run.queued-to=false` |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| Substring matching | **removed**: an id matches whole, or by its tail | the substring rule is what lets `1114` match by date (C2) |
| Digits naming nothing, while an id ends in them | refused; the hint names `id:<digits>` when such an id exists | the hint keeps the convenience of today's fallback without its guess |
| How a relaunch ignores the key | `--resume`, `--again` and `--resume-queue` add `--set heimdall.run.queued-to=false` to the command they relaunch | it is the documented "not this time", so there is no second mechanism |
| `watch -i` and `stop -i` | take a reference, not only an integer | one rule wherever a run is named |
| `p<n>` without a colon | refused | `p12` reads as a typo and collides with an id's tail (audit 2e) |

## Not yet specified

- None that is a question. TAB completion's candidates for the forms (`pid:`, `id:`) are written at the step, from `complete.py`'s existing option handling.

## Always / Never

- **Always:** one resolver for every option that names a run; the index read once, at the job's start, and the run's id written into the entry (as `cli.py:1062, 1074` already do for the flag).
- **Never:** a guess from a number's size or from what is live; a key in a file that names a target other than `queued-to`; a change to `runs.VERSION`.

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | the resolver and every option rewired | the tests of [Implementation](Implementation.md) P1 pass; `--again 5322` with three live runs is refused, naming `id:5322` | none | S |
| P2 | `watch N`, `stop N`, `-i` references | `heimdall watch 2` follows `[2]`; `heimdall stop pid:4242` equals `stop --pid 4242` | P1 | S |
| P3 | `queued-to` in a file | the done-when of [Functional](Functional.md) §2 holds | P1 | S |

## Progress

| Phase | Status |
|---|---|
| P1 | not started |
| P2 | not started |
| P3 | not started |
