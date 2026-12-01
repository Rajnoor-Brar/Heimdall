---
id: live-watch-eta
summary: the live view's summary line ends in a rough time left: the events left over the events a second now
affects: watching, events
---

# The watch's time left

## Now holds

- `run started` carries `point_events`: each point's events (`p.events`), keyed by the point's name, for the points with an index above 0 (`stages.started`).
- The summary line, `running R · done D/T · failed F · E ev/s`, ends in ` · ~<duration> left` (`watch_reducer.State.eta`). The events left are:
  - for a running point: its tool with the largest `total`, that total less its `done`, or the point's whole count while none of its tools has reported a total;
  - for every point not yet begun and not ended or skipped: its `point_events`.
  The rate is each running point's fastest tool, summed, so Rivet reading Pythia's events does not count them twice. The `E ev/s` shown beside it is still every running tool's rate added up, so the two can differ.
- No guess is shown when the run gave no `point_events` (an older worker, a run of no events) or when nothing has a rate yet.
- It assumes the points still to start will run at today's aggregate rate, so it is rough: it is high while fewer points run than the cap allows, and low when the points left are slower.

## Decisions

- **V483** The time left is events left over the rate now, each point's events counted once. Gave up: a per-point history fit.

## Stable pages need

- watching: the summary line's time left and how it is made. events: `run started`'s `point_events`.
