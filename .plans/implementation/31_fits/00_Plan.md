# Round 31: curve fitting

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q11.** iminuit for fits; polynomials by numpy alone. **The download is approved here:** iminuit's wheel from PyPI for the stack's Python (3.12, manylinux x86_64), about 0.4 MB, numpy its only dependency (already in the stack). Step P5e.0 prints its exact file name and size before installing, and blocks if the wheel is over 2 MB, needs another package, or PyPI is unreachable (it was from this machine on 2026-11-30: HTTP 000).

**Assumptions written for this round:**
1. iminuit is added to `python_packages` and installed into the stack's venv by the stack's own command for Python packages (`heimdall stack` / bifrost: read which at P5e.0); the venv's package set is not in any identity (P5e.0 verifies with a grep of `identity.identity_parts`, and blocks if it is).
2. An expression model allows names, numbers, `+ - * / **`, and `exp`, `log`, `sqrt`, `sin`, `cos`; `erf` is not offered (it would need scipy).

## Found while planning (at `909c126`)

- **The stack's Python packages** are `recipes/settings.toml:35`'s `python_packages`.
- **PyPI** was unreachable from here on 2026-11-30 (`curl` returned 000).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P5e](P5e.md) | P5e.0 iminuit named and installed; item 4 | each step's check | round 25 | M |

The fast suite runs at the phase's end, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| the gate's answers | as above | the developer's words, 2026-11-30 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: an existing page changes only where the gate or an assumption says it does, and `changed.txt` (scratch) lists it.

## The ledger

| Source item | Home |
|---|---|
| design 16 P5e | P5e's steps |
| the developer's items 4 | P5e |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds 26 to 35, no pauses), `819d7fe`. Rounds 29, 30 and 31 were built in one tree and committed one concern a commit (split by snapshot; round 30 tested alone at its commit too). The whole suite at `819d7fe` (all three; iminuit from scratch on `PYTHONPATH`): 7 failed, 3985 passed, 3 skipped: the six known palette floors and the flake filed in round 27. Copy at `819d7fe`: no page changed from round 28 (`changed31.txt`, 0 lines): every new key defaults to the earlier look. Closed.
- Open for the developer: iminuit is not in the stack (P5e.0's log, Notes). `bifrost -python iminuit` adds it (it rewrites machine.toml's base_pypi and makes the base again); until then the models past the polynomials draw nothing and say "needs iminuit".
