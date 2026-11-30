# P2: the streams grow with points, not events (design P8; R17–R21; gates F, G, H, I)

Live doc: `docs/live/records.md` (the costs: 07 §2's per-point figures, and what the run log and the hub keep), and `docs/live/event-volume.md` (`id: live-event-volume`, `affects: events, live-runs`, `issue: none`). Its Now holds: what `RunLog` and the `Hub` keep of `xsec`; that heartbeats stay in the reader; that repeats are said once and counted. Its No longer holds: "the run log writes every `xsec`" and "the hub keeps every event of a running point". Decision notes V463 (F, G) and V464 (I).

## P2.1 The run log keeps σ as it keeps progress (S) · R17, F
- **Acceptance:**
  - `RunLog.event` handles a non-final `xsec` as it handles `progress`. It writes at most one every `PROGRESS` seconds for each `(point, tool)`, and holds the latest one it did not write.
  - An `xsec` with `final: true` is always written.
  - At that tool's `exit` event, a held `xsec` or `progress` newer than the last written one is written, before the `exit`.
  - Compaction is unchanged.
- **Files:** `framework/runner/events.py`; `docs/live/event-volume.md`, `docs/live/records.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runlog.py`
- **Seam:** `test_runlog.py`. Feed a `RunLog` 10,000 `xsec` events with `t` 0.2 s apart for one point and tool, then a final one and an `exit`. The file holds about `10,000 × 0.2 / 60 + 1` running σ lines (34), the final one, and the `exit`. A rule-made σ (no `final`) followed by an `exit` keeps its last value.
- **Blocked by:** none.
- **Log:**

## P2.2 The hub keeps a running point's σ and messages as their latest (S) · R18
- **Acceptance:**
  - `Hub._keep` keeps `xsec` in `_latest`, with `progress` and `line`.
  - A running point's `log` events are kept once each distinct `(tool, level, msg)`, at most `status.SIGNALS` of them. The repeats are already counted by the reader (P2.3).
  - The module docstring's "what the hub keeps" names this.
- **Files:** `framework/runner/events.py`; `docs/live/event-volume.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_status.py tests/runner/test_runs.py tests/runner/test_detach.py`
- **Seam:** a `Hub` fed a point's start, 100,000 `xsec` and 100,000 copies of one `log`: `backlog()` holds under 100 events, and the last `xsec`'s value. Find the hub's existing tests with `grep -ln "Hub(" tests/runner`.
- **Blocked by:** none.
- **Log:**

## P2.3 A repeated message is said once, then counted (M) · R19, G
- **Acceptance:**
  - In `status.Reader._emit`, a `log` message goes onto the bus only the first time its key is seen. The key is `(level, the text with each run of digits as #)` (assumption 5). Past `SIGNALS` distinct keys, nothing more is said, and `_keep`'s counts are unchanged.
  - The point's ending event (`execute.py`, the `{"k": "point", "state": …}` emit after the attempt is recorded) carries `repeats: {tag: {msg: count}}` for each message said more than once. Each count is `_keep`'s, through `Reader.signals`, and the key is absent when there are none.
  - `watch_reducer` sets a point's `said[level][(tag, msg)]` from `repeats` when the point ends, so a view counts as before.
- **Files:** `framework/runner/status.py`, `execute.py`, `watch_reducer.py`; `docs/live/event-volume.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_status.py tests/runner/test_logging.py tests/runner/test_attempts.py`, and then the watch tests (`grep -ln watch_reducer tests/runner`).
- **Seam:** `test_status.py`: a reader fed 10,000 lines `WARN event N skipped` (N counting up) through a filter rule with `emit = "warn"` gives one `log` event, and its `signals("warn")` counts 10,000. The point's ending event in an executor test carries the count.
- **Blocked by:** none.
- **Log:**

## P2.4 Heartbeats stay in the reader (XS) · R20, I
- **Acceptance:**
  - `status.Reader._emit` applies a `heartbeat` to its state (`apply`) and puts nothing on the bus.
  - `--journal` therefore writes no heartbeat (I).
  - The stall tests pass unchanged.
- **Files:** `framework/runner/status.py`; `docs/live/event-volume.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_status.py $(grep -rln "stall" tests/runner | tr '\n' ' ')`
- **Seam:** a reader fed a `heartbeat` line on its status fd: no bus event, and `state.last_activity` moved.
- **Blocked by:** none.
- **Log:**

## P2.5 `--plan` states what the run will write; the journal states its rate (S) · R21, H, I
- **Acceptance:**
  - `record.RECORD_BYTES = 40_000` and `RECORD_FILES = 15` (assumption 6).
  - `session_plan.print_plan` prints one line after the count line (`:255`): `records and logs: about <size> in <files> files`. With `logs` kept, it adds `, and each tool's whole output`. With `journal` kept, it adds `; the journal: about <size>`. That size is points × events ÷ 100 ÷ threads × 204 bytes, Pythia's σ rate (07 §2), said as "for a Pythia chain".
  - Sizes print through `paths.human_size`.
  - `--journal`'s help (`cli_parse.py`) and `paths.KEEP_WORDS["journal"]` say "every event but heartbeats: about 2 MB a point per million events at one thread, for Pythia".
- **Files:** `framework/runner/record.py`, `session_plan.py`, `cli_parse.py`, `paths.py`; `docs/live/records.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_plan.py tests/runner/test_keep.py tests/runner/test_flags.py`
- **Seam:**
  - `test_plan.py`: the line for 10,000 points (a sweep fixture with the count asserted from `len(plans)`), with and without `--journal`;
  - a fixture run's records and logs folders measured (`du`-like, in Python) and held within a factor of two of `RECORD_BYTES` and `RECORD_FILES` a point.
- **Blocked by:** P2.1–P2.4.
- **Log:**

**At P2's end:** ruff, mypy, and the fast suite (00_Plan).
