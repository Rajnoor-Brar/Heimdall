# P4 · matplotlib's own terms, and its speed

**What the code does today (read 2026-11-30):**
- `mpl/backend.draw` (`:82-110`) already uses a `ProcessPoolExecutor`, with `os.cpu_count()` workers. That ignores the CPU affinity `taskset -c 0-5` sets, so a drawing under `taskset` still starts one worker per core of the machine. This is an invariant's breach (Go light), found here.
- Each page goes through pyplot: `plt.rcParams.update` (global), `plt.figure`, `savefig` per format, `plt.close` (`:172-183`).
- `bars.page` does the same (`bars.py:180`, `:214-238`).

**Verified when:**
- Pages no redefinition touches are byte-identical to P3's.
- The pages a redefinition changes are listed (`changed.txt`) and read by the developer (⏸).
- The copy's drawing and stats times are logged against P0.4's `times.txt`.

## Steps

Moved to [round 25](../../implementation/25_mpl_native/P4_mpl_native.md) on 2026-11-30, which owns them now.
