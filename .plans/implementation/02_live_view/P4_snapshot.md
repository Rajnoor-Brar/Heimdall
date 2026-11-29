# P4: the snapshot

Verified when a watcher that connects to a run of 1,000 ended points gets one `snapshot` event naming them, not 1,000 points' events, and the hub's memory grows with points, not events.

The developer's addition of 2026-11-23 (D1, D2): a late watcher learns what already ended from one snapshot the run's process keeps in memory. Runtime state stays off disk (the developer, 2026-10-03), and no file is added.

## P4.1 The hub keeps one state per point · M
- **Acceptance:**
  - **What `Hub` keeps** (`events.py:198`). Today `_kept` holds every event of the current run but a tool's progress and lines, and a late watcher is sent all of it (`:264`). It becomes three parts:
    - `_run`: the current run's `run` events, its `say` events (the last 50 only) and its `step` events;
    - `_running`: for each running point, keyed by `(event.get("run"), point)`, its own events since it started. A point's events are every event whose `point` is its name;
    - `_ended`: for each ended point, keyed the same way, one record: the point's ending event as emitted (`state` one of `done`, `failed`, `stopped`, `skipped`), with `"started"` added (its `started` event's `t`, or `None` for a skipped point). When a point ends, its `_running` entry is dropped.
    
    `_latest` (a tool's latest progress, line and count) is kept as today, and an entry is dropped with its point.
  - **What a late watcher is sent,** in this order:
    1. the greeting;
    2. `_run`'s events;
    3. one event `{"k": "snapshot", "v": VERSION, "t": <now>, "ended": [<_ended's records, by index>]}`, with `run` set when every record has the same `run`. A sweep of runs sends one snapshot per run key;
    4. each running point's events, by index;
    5. `_latest`'s events;
    6. then every event live, as today.
  - **A run alone** resets the three parts, as `_kept` is reset today (`:240-242`).
  - **The module docstring** (`events.py:3-40`) says the snapshot, in place of "the current run's events so far", and lists `snapshot` among the kinds.
- **Files:** `framework/runner/events.py`, `tests/runner/test_detach.py` (it holds the `Hub` tests; find them with `grep -n "Hub(" tests/runner/test_detach.py`), `docs/live/live-view.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_detach.py tests/runner/test_status.py tests/runner/test_runs.py tests/runner/test_queue.py tests/runner/test_live.py`.
- **Seam:** a `Hub` fed real event dicts (`run started`, then 1,000 points each `started`, `tool started`, `exit` and `done`, and 3 more left running), then connected to with `events.connect`. The test reads the backlog until the first live event it sends after connecting, and asserts:
  - one `snapshot`, whose `ended` holds the 1,000 points in index order;
  - the backlog holds fewer than 30 events beyond that snapshot;
  - `len(hub._running) == 3`.
- **Blocked by:** P3.
- **Log:**
  - 2026-11-25: `Hub._keep` sorts each event into `_run` (run, step, say, a point-less event; says trimmed to `SAYS` = 50), `_running[(run, point)]`, `_ended[(run, point)]` (the ending event, `started` added; the point's `_latest` entries dropped), `_latest[(run, point, tool, kind)]`; a point's event before its start goes to `_run`, one after its end is dropped. `Hub.backlog()` builds the order the plan names, one snapshot a run key. Docstring and live doc updated. Seam in tests/runner/test_status.py, beside the other Hub tests (the plan named test_detach.py, which holds none): 1,000 done and 3 running; one snapshot of indices 1..1000, fewer than 30 events beside it, `len(hub._running) == 3`. The test reads the greeting before its live event (the backlog is taken at accept). Check: 281 passed.

## P4.2 The views take a snapshot · S
- **Acceptance:**
  - `watch.State.apply` (`watch.py:153`) takes a `snapshot`. It registers each record as an ended point, so the summary line's `done D/T · failed F` counts it, and returns one item `("ended", groups)`, where `groups` is P5.2's. It returns no block for a snapshot's points.
  - Until P5 draws it, `PlainView._show` and `LiveView` print `("ended", groups)` as one line per group: `<n> points <group>`. P5.2 replaces that line with the grid.
  - A point whose live events arrive after the snapshot is drawn as today.
- **Files:** `framework/runner/watch.py` (`State.apply`, `_show`), `tests/runner/test_live.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py`.
- **Seam:** a `watch.State` fed a `run started`, a `snapshot` of 12 points (8 done, 3 failed, 1 skipped), then one point's live `started` and `done`. Its items are one `("ended", …)` and then that point's block. A `LiveView` rendered into the round's 100×24 console shows `done 9/13 · failed 3` in its summary line.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-25: `State.apply` takes `snapshot`: each record counted by `verdict_of` (a held skip is `held`, not done; live skips too), the run's point number moved on past them, one `("ended", groups_of(records, record))`. `groups_of` and `GROUPS` already P5.2's (word, hint, names by index); `State.record[run]` is the run's <A>/<E>/<R> from `run started`'s `record`. `_show` prints a line a group until P5.2. Seam: the State's items are title, ended, block (point 13/13); the LiveView's summary reads `done 9/13 · failed 3`, rendered after the snapshot alone (the plan's 9 counts the skipped one with the 8; after the live point's `done` it would be 10). Check: test_live 68 passed; test_status, test_detach, test_runs passed.
