# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-15, 4.1: a stage ends by a `step` event with no name** (`Reporter.close`), not by "the stage's last step ending" (Design P4): the reducer cannot know which step is last. R2's three states are kept. (V347)
- **2026-11-15, 4.1: a Reporter is callable**, `say` by another name, and `progress.of(say)` wraps a bare function, so every caller that hands the plot stage `print`, `bus.say` or a list's `append` works unchanged; only `draw_run` with a run's bus emits events.
- **2026-11-15, 4.1: the `stats` step's label is `stats` whether its numbers are measured with the pages or apart**, so `plot: statistics of …` (with the pages) is `stats: statistics of …`; `_tables`' `who` is gone.
- **2026-11-15, 4.1: a backend's step (`plot (mpl)`) ends with no line of its own** in 4.1: the backend says its last line itself (it already labels it `plot (mpl): …`). 4.3 counts its pages.
- **2026-11-15, 4.1: R8 (sweeps on threads) needs no prefix today**: no drawing runs on a thread of its own (`grep -n "Thread(" framework/runner/*.py`); a pipelined sweep's runs emit through a `RunBus`, whose `run` names each section. `Reporter(prefix=)` is there for a plain thread's lines.
- **2026-11-15, 4.1: the watch socket keeps a step's latest count** (as a tool's progress), and the run log its counts once a minute, keyed by kind as well as point and tool.
