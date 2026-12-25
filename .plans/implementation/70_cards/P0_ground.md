# P0 · The ground

### P0.1 What must not move · XS
Before any code, record for every configuration of every fixture errand: each point's identity, its final cards, and the configuration's baseline (`serials.baseline`).

- **How:** a script outside the package, `~/Scratch/cards/ground.py`, that plans as `tests/golden/test_identity_golden.py` does and writes one JSON; `--compare` prints what differs by configuration and point. It writes in `forge/scratch/` and `~/Scratch/` alone.
- **Acceptance:** two runs at the same commit compare equal.
- **Check:** `python -m pytest -q tests/golden/test_identity_golden.py tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py`, and the script's own compare.
- **Blocked by:** the stack build on this PC. If a tool is not built, its configurations are listed as not covered.
- **Log:** 2026-12-25, done at `c35a2cb0`. `~/Scratch/cards/ground.py` records 46 configurations and 197 points, none left out; two runs compare equal (`before_1.json`). The stack build was still running and no app of Heimdall's is built on this PC, so planning was given placeholder executables ([Notes](Implementation_Notes.md) N1). Against the golden file every part of all 197 points is as kept but nine `prepare` keys, which hash this PC's own generators ([Issues](Implementation_Issues.md) R1): `~/Scratch/cards/golden_diff.py` counts those apart, and "anything else: 0" is this round's golden check. The named tests before any code: 423 passed, 4 failed (R1, R2).
