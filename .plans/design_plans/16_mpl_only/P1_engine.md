# P1 · The numpy engine

**Where:** `framework/plot/engine/`, a package of plain functions over numpy arrays. It imports numpy, and yoda in `load.py` alone. It never imports matplotlib or the runner's drawing modules; `runner.errors` and `runner.hepfiles` are allowed, as `mpl/transforms.py` uses them today. Its rank sits below `runner/plot*.py`; the rank check (`test_imports`) gets its line.

**The port's order is Paint's** (`main.cc` `one()`, paint.md § A page): load → void → align → normalise → envelope → x range and gutter → statistics span → explicit x ends → logit x → y range → explicit y ends → logit y → legend → statistics → ratio.

**Verified when:** `PYT tests/runner/test_engine*.py` passes against every golden. On the copy, `forge/scratch/mpl-only/compare.py` finds every page's answers equal: ranges and legend exactly (floats to 1e-9 relative), ratio and statistics to 1e-12 relative, NaN for NaN.

## Steps

Moved to [round 23](../../implementation/23_engine/P1_engine.md) on 2026-11-30, which owns them now.
