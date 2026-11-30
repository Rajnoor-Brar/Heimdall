---
id: live-event-volume
summary: the event streams grow with points, not events: σ throttled in the run log, the hub's backlog bounded, a repeated message said once and counted, heartbeats kept in the reader
affects: events, live-runs
issue: none
---

# Event volume (live)

## Now holds

- **The run log keeps σ as it keeps progress** (`events.RunLog`): a running `xsec` (no `final`) is written at most once every `PROGRESS` seconds (60) for each point and tool, and the latest one not written is held. A final `xsec` is always written. At the tool's `exit`, its held `progress` and `xsec`, when newer than the last written, are written before the `exit`, so a rule-made σ (Sherpa's, no `final`) keeps its last value. Compaction is unchanged.
- **The hub keeps a running point's σ and messages as their latest** (`events.Hub._keep`): `xsec` is kept with `progress` and `line` as the latest for each tool; a running point's `log` events once each distinct `(tool, level, msg)`, at most `events.SIGNALS` (50, the number an attempt keeps, which `status` imports). A late watcher's backlog grows with points, not events.
- **A repeated message is said once, then counted** (`status.Reader._emit`): a `log` message goes onto the bus only the first time its key is seen, the key its level and its text with each run of digits as `#` (`status.said_key`: "event 1234 skipped" and "event 1235 skipped" are one). Past `SIGNALS` distinct keys a level's messages are counted, not said. The attempt's counts (`Reader.signals`) are unchanged.
- **The point's ending event carries the counts** the bus was not told: `repeats: {level: {tool: {message: count}}}` (`Reader.repeats`: a message said once and seen again, one whose key was said already, and `…` for those past `SIGNALS`), absent when there are none. The view (`watch_reducer`) sets its block's counts from it, so a block counts as the attempt does.
- **Heartbeats stay in the reader** (`status.Reader._emit`): a `heartbeat` moves the tool's state (`last_activity`, which the stall detector reads) and goes on no bus, so neither a watcher, the run log nor `--journal` sees one.
- **A cut status line is resynchronised** (`status.Reader._lines`): a status line that does not parse (its end dropped by a full pipe, so it runs into the next) is read again from its last `{"t": ` after its start, and counts as one lost line, as does a bad line with no such mark. The count is the tool's `status_lines_lost` in `Reader.reported()`, so it reaches the attempt and `provenance.json`'s result, outside the identity.

## No longer holds

- The run log writes every `xsec`: about 5,000 lines a point per million events at one thread for a Pythia chain.
- A tool's `heartbeat`, twice a second from `Status.hh`, on the bus and in the journal.
- A cut status line lost the whole line it ran into, and nothing counted it.
- Every repeat of a tool's warning or error goes onto the bus.
- The hub keeps every `xsec` and `log` event of a running point for a late watcher.

## Decisions

- **V463** A stream grows with points, not events (gates F, G): the run log keeps a running σ once a minute for each point and tool, plus every final value; a repeated message is said once, then counted, the count in the point's ending event and its attempt.
- **V464** `--journal` keeps every event but heartbeats, and its help states its rate (gate I): it is for replay and tests, so it keeps what a watcher sees; its cost is said, not bounded.
- **Off the plan** (round 21's implementer, awaiting the developer's yes): `repeats` is keyed by level first, `{level: {tool: {message: count}}}`, not the plan's `{tool: {message: count}}`, since the view keeps its counts by level.

## Stable pages need

- `events`: what the run log and the hub keep of `xsec` and `log`.
