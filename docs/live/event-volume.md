---
id: live-event-volume
summary: the event streams grow with points, not events: σ throttled in the run log, the hub's backlog bounded, a repeated message said once and counted, heartbeats kept in the reader
affects: events, live-runs
issue: none
---

# Event volume (live)

## Now holds

- **The run log keeps σ as it keeps progress** (`events.RunLog`): a running `xsec` (no `final`) is written at most once every `PROGRESS` seconds (60) for each point and tool, and the latest one not written is held. A final `xsec` is always written. At the tool's `exit`, its held `progress` and `xsec`, when newer than the last written, are written before the `exit`, so a rule-made σ (Sherpa's, no `final`) keeps its last value. Compaction is unchanged.

## No longer holds

- The run log writes every `xsec`: about 5,000 lines a point per million events at one thread for a Pythia chain.

## Decisions

- **V463** A stream grows with points, not events (gates F, G): the run log keeps a running σ once a minute for each point and tool, plus every final value; a repeated message is said once, then counted, the count in the point's ending event and its attempt.

## Stable pages need

- `events`: what the run log keeps of `xsec`.
