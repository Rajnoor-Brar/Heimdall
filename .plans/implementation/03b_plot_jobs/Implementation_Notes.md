# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-15, 4.1: a stage ends by a `step` event with no name** (`Reporter.close`), not by "the stage's last step ending" (Design P4): the reducer cannot know which step is last. R2's three states are kept. (V347)
- **2026-11-15, 4.1: a Reporter is callable**, `say` by another name, and `progress.of(say)` wraps a bare function, so every caller that hands the plot stage `print`, `bus.say` or a list's `append` works unchanged; only `draw_run` with a run's bus emits events.
- **2026-11-15, 4.1: the `stats` step's label is `stats` whether its numbers are measured with the pages or apart**, so `plot: statistics of …` (with the pages) is `stats: statistics of …`; `_tables`' `who` is gone.
- **2026-11-15, 4.1: a backend's step (`plot (mpl)`) ends with no line of its own** in 4.1: the backend says its last line itself (it already labels it `plot (mpl): …`). 4.3 counts its pages.
- **2026-11-15, 4.1: R8 (sweeps on threads) needs no prefix today**: no drawing runs on a thread of its own (`grep -n "Thread(" framework/runner/*.py`); a pipelined sweep's runs emit through a `RunBus`, whose `run` names each section. `Reporter(prefix=)` is there for a plain thread's lines.
- **2026-11-15, 4.1: the watch socket keeps a step's latest count** (as a tool's progress), and the run log its counts once a minute, keyed by kind as well as point and tool.
- **2026-11-15, 4.3: plotting closes before the report**, so a drawing with a report is two blocks, `plotting` then `reporting`, rather than one stage holding both; a report's failure is `reporting`'s verdict. The report's own drawing (when it draws for itself) is steps under `reporting`. (V350)
- **2026-11-15, 4.3: pdflatex runs as two single passes** (`runs=1` twice) so each pass is said as the `report` count's phase; the same two runs as before.
- **2026-11-15, 4.3: `_paint` counts a batch's end only when its lines did not count every page** (`done.counted`): with both, a page was counted twice, a fault 4.2 left.
- **2026-11-15, 5.2: the stage reaches the entry through the Recorder**, from the stage's step events, not by `runs.update(id, stage=…)` in `draw_run` (R10): the Recorder keeps the entry in memory and writes it whole, so an update made beside it would be written back over; and the step's count (R13) is kept the same way. A drawing with no step (nothing to draw) sets no stage; between `plotting`'s close and `reporting`'s first step the run reads `running` for that moment. (V351)
- **2026-11-15, 5.2: R9's `RunState.shown` is the existing `text`**: `RunState.shown` was already a field (the verdict as written), so `text` gives the stage for a live run, and `house.shown_word(state)` gives the one word for the colour and for `--state`.
- **2026-11-15, 5.2: `RunEntry` gains `stage` and `step` as fields**, so this version reads them as its own (an older one keeps them in `extra`, 5.1).
- **2026-11-15, 5.3: the current list's heading is `current`** (was `live`): with `live` a state never shown, the heading said a word R9 keeps off the screen. The refusals read `no run [N] in the current list: it holds M` / `it is empty`, and `no run of pid N in the current list`. `queued-to = N names no live run` stays: it says what the run would be queued to, a live run.
- **2026-11-15, 5.3: `--plots` without a history list is taken and does nothing**: the current list shows a live plot job anyway.
