# 04 · The live view and progress

Source: `Prompt.md`: "watch rendering issues when too many points"; "improper progress tracking especially where it really doesn't cost much, compared to the value of knowledge". Stage 1, read at `fc70439`.

## Findings

### 4.1 With more points running than the terminal has rows, the view is cut and its keys lost · high · confirmed by running · closed 02/P1.2
`LiveView.render` (`watch.py:513-545`) draws every running point: a heading, a row per tool, a note, a blank line, then the keys hint last. Nothing bounds it by the terminal's height. Rendered with rich into a 100×24 console (a throwaway script on `watch.State` and `LiveView.render`, not kept):

| Points running (2 tools each) | Rows rendered | Terminal rows |
|---|---|---|
| 4 | 17 | 24 |
| 8 | 33 | 24 |
| 30 | 121 | 24 |

`Live(…, transient=True)` (`watch.py:449`) takes rich's default `vertical_overflow = "ellipsis"`: what passes the height is cut. So past about 5 points the bottom points and the keys hint (`d`, `q`, `p`) are not shown, and a `parallelism` of 8 or more always loses them. What the developer saw on a real terminal was not checked here: the lab PC's run is the probe that closes this. **Proposed:** a frame fitted to `console.size.height`: the keys and a one-line summary (`running 30 · done 112/288 · failed 2 · 41 ev/s`) always shown; then as many points as fit, the longest-running first, each to one line (its slowest tool's bar) once they do not fit in full; the rest as `… and 22 more`. **Check:** a test renders 30 points into a 24-row console and finds the keys on the last row and no row past 24.

### 4.2 The statistics count is done before the slow part begins · high · confirmed by reading · closed 02/P2.1
`statstable.write_set` (`statstable.py:168-183`) calls `counted(n)` as each page's numbers are read (fast), then `module.draw` makes every bar graph and the summary with no count at all. I-168 measured `bars.page` at 317 s and the summary at 48 s of a 334–368 s pass. So the `stats` row reaches `492/492` within seconds and then stands still for about six minutes. **Proposed:** the count moves as `bars.draw` finishes each page (it loops over pages already), and the summary is a phase of its own (`phase = "summary"`), as the report's passes are (`report.py:2454`). Costs one callback. **Overlaps** I-168. **Check:** a test hands `write_set` a counter and finds its last call after the last bar graph.

### 4.3 What else runs without a count · low · plausible · closed 02/P2.2 (setup --example postponed)
Long steps found with no `step`/`count` event: the summary's LaTeX (4.2), `library adopt` and `library verify` over a whole Assignment, `clean`'s scan, `setup --example`'s first build, and the pre and post tools (which have a tool row but no total). Each is cheap to count by the unit it loops over. Not measured. **Check:** each named step emits `step … started` with a total, and the plain view prints its count.

### 4.4 The plain view and the live view disagree on what a step is · low · plausible (the first half read; the worker's log not run) · closed 02/P3.1, no change needed
A stage's step is a row in the live view (`State._step`), and in the plain view only its last line (`progress.py:61-69`, with no bus). A worker's log (`--detach`) is plain, so a detached drawing's log has no progress until each step ends; the run's progress line every `worker_every` (10 min) covers points only (`cli.py:1923`). **Check:** a detached `heimdall plot`'s log has a count line at least every `worker_every` while a step runs.
