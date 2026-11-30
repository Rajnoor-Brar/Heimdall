# P8 The streams grow with points, not events · M

Closes R17–R21 of [07_volume](../../audits/records/07_volume.md). Blocked by: none. Built second, after P1: it holds the two high findings found by measurement. Gate 2's answers (F–I) shape it.

**Acceptance:**
1. **The run log (R17):** `RunLog` keeps a running `xsec` as it keeps `progress`: the latest once every `PROGRESS` seconds for each point and tool, and every `xsec` with `final: true`. A test runs a point of 1M events at 1 thread with a fake tool that sends an `xsec` every 100 events, and finds at most a few dozen `xsec` lines.
2. **The hub (R18):** `Hub._keep` keeps `xsec` as the latest, as it keeps `progress`. A running point's `log` events are kept one each distinct message, with a count, at most `status.SIGNALS`. The module's docstring states what it keeps. A test emits 100,000 `xsec` and 100,000 copies of one warning for one running point, and finds the backlog under 100 events.
3. **Repeated messages (R19, with G):** `status.Reader` says a message the first time, then counts its repeats. The count goes in the point's ending event and in the attempt's tool record, where `SIGNALS` already counts it. A test feeds 10,000 identical warnings and finds one `log` event and a count of 10,000. Sherpa's progress-borne `XS` is throttled with the run log's `xsec`.
4. **Heartbeats (R20):** the reader does not emit a `heartbeat` onto the bus; `last_activity` is set as now. The stall tests pass unchanged.
5. **Telling the size (R21, with H):**
   - `--plan` states the expected size of the run's records and logs: points × the per-point costs of 07 §2, with `--logs` and `--journal` when asked, using constants in `record.py` that a test holds against a measured run.
   - `--journal`'s help states its rate.
   - `docs/live/records.md` states the costs.

**Files:** `events.py`, `status.py`, `session_plan.py`, `cli_parse.py` (the help), `docs/live/records.md`, and a live doc for `events` (its Now holds changes: what the run log and the hub keep); tests.

**Seams:** `tests/runner/test_runlog.py`, `test_status.py`, the hub's tests (`test_watch*`), `--plan`'s output tests.

**Not in it:**
- App_Pythia's unthrottled `xsec` at the source. It is filed with E's `Status.hh` issue, for the next rebuild made for another reason, and P8 makes it harmless meanwhile.
- The journal's contents: by F and I, the journal stays the full record, without heartbeats.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner -k "runlog or status or watch or hub or plan"`, then `python -m pytest -q -m 'not slow'`.
