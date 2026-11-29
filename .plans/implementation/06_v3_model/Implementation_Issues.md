# Round 06: implementation issues

## P2: `Errand.configuration` is already a method
The name table renames the field `default_configuration` to `configuration`, but `Errand.configuration(name)` is a method (104 calls in framework/runner and tests). A dataclass cannot hold both: the method would become the field's default. P2 has to rename one of them. **Settled (54e636e):** the method is `Errand.pick(name)`, a mechanical change at each call, so the field takes the v3 name as the table says.

## P5: a field renamed in P2.2 was still read by its name, as a string
`plotdoc.known` asked `hasattr(configuration, "tools")`; P2.2's grep reads `\.tools\b`, not a string. Every plot document since P2.2 left `[axes].fixed` empty. **Fixed (30e56e0)**; the snapshot test now asserts the fixed values. A grep for the other old names as strings (`hasattr`/`getattr`) found no other.

## P6.2: work dir 1's `legacy/eic` was read before this round and is refused now (for the developer)
Its `legacy/<config>.toml` is a v3 file importing `legacy/common.toml`, a v2 file with `[prelim]` and `[static]`. The translation of P3's past let those v2 tables through; v3 has neither, and V402 refuses a retired table as an unknown one. Now the refusal names `common.toml` (de6f5e2) rather than the file importing it. Work dir 1's `heimdall check` is otherwise as before the round (54b773c, checked from a worktree): 19 failures then 18 plus this one; work dir 2's 3 are unchanged. Rewriting `common.toml` is a work-dir write: not done, it needs your word.

## P6: V402 is contradicted by "is now" texts outside this round
`config.py` refuses `[plot].legend` with "[plot].legend is now part of the style" (two places). V402 says no "is now" message. Left: it is a `[plot]` key, round 09's. The `[run] is now [errand]` of `heimdall explain` was this round's (messages) and went in de6f5e2.
