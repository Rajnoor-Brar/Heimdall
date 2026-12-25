# P0 · The ground

### P0.1 What must not move · XS
Before any code, record for every configuration of every fixture errand: each point's identity, its final cards, and the configuration's baseline (`serials.baseline`).

- **How:** a script outside the package, `~/Scratch/cards/ground.py`, that plans as `tests/golden/test_identity_golden.py` does and writes one JSON; `--compare` prints what differs by configuration and point. It writes in `forge/scratch/` and `~/Scratch/` alone.
- **Acceptance:** two runs at the same commit compare equal.
- **Check:** `python -m pytest -q tests/golden/test_identity_golden.py tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py`, and the script's own compare.
- **Blocked by:** the stack build on this PC. If a tool is not built, its configurations are listed as not covered.
- **Log:**
