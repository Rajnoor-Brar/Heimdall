---
id: live-live-view
summary: The live view fits its terminal: a summary line, points in full while they fit, else one line each with … and N more; the keys always last.
affects: watching, live-runs, events, outputs
---

# The live view (live)

## Now holds

- The live view (`runner/watch.py`, `LiveView.render`) fits its frame to the console's height, read at each refresh, so a resize redraws at the next one (round 02 P1.2). Top to bottom:
  - the summary line, `running R · done D/T · failed F · E ev/s` (`State.summary`): a point skipped as complete counts as done; a stopped one is neither done nor failed; the rate is the running tools' rates added;
  - a blank line, then the running points in full (a heading, a row per running tool, its notes), as before, while they all fit;
  - when they do not, each point on one line, the longest-running first: its heading and time, then its slowest tool's row (the least done of its total). Past the last line that fits, `… and N more`;
  - with fewer than 4 rows left for points (`LiveView.FEWEST`), no point: only the summary and the keys;
  - a blank line and the keys hint, always on the last row.
- `rich.live.Live` crops what overflows (`vertical_overflow="crop"`), as a guard only: the frame never overflows.

## Stable pages need

- watching, live-runs: the live view's summary line, its fitting to the terminal's height (points in full, else one line each, `… and N more`, the summary alone under 4 rows), the keys always on the last row.
