# 31 · 04 · Progress, rate, ETA, beats

Every number the watcher shows is computed by the staff member closest to its data, written into a `.state` with its method, and only rendered by the watcher. Written for G20 a, G21 a, G22 a.

## Who computes what

| Number | Computed by | From | Into |
|---|---|---|---|
| a tool's count, total, rate, time left | worker | its status pipe or filters | `ToolRow` |
| a task's progress, rate, ETA | worker | its tools, the task weights, the chain weights | `WorkerRow` |
| a foreman's done/failed, rate, progress | foreman | its workers' beats | `ForemanState`, `ForemanBeat` |
| a point's progress (shards folded), stage progress, run progress, fleet rate, run ETA, counts | overseer | foremen's beats, `work.db` | `OverseerState` |
| a staff member's health (`ok`/`slow`/`unheard`/`lost`) | its parent | beat arrival times on the parent's monotonic clock | its row |

## A task's progress

A task `j` is in one state `s_j`. With the task weights `w_p + w_c + w_w = 1` (`[errand.task_weights]`, defaults 0.05 / 0.90 / 0.05):

$$P_j = \begin{cases} 0 & s_j \in \{\text{queued}, \text{leased}\} \\ \tfrac12 w_p & s_j = \text{prep} \\ w_p + w_c\, C_j & s_j = \text{compute} \\ w_p + w_c & s_j \in \{\text{wrap}, \text{committing}\} \\ 1 & s_j = \text{done (Committed received)} \end{cases}$$

**Compute's fraction `C_j`** over the chain's groups `g` (a group = the tools that run at once, joined by FIFOs), with the chain weights `ω_g` (`[errand.chain_weights]`: a table `tag = weight`, a group's weight its first listed tool's, else 1; a tool with `flash_fast = true` in its folder defaults to 0):

$$C_j = \frac{\sum_g \omega_g\, f_g}{\sum_g \omega_g}, \qquad f_g = \begin{cases} 1 & g \text{ ended} \\ \min_{t \in g,\ X_t \text{ known}} \operatorname{clamp}\!\left(\tfrac{x_t}{X_t}, 0, 1\right) & g \text{ running, some } X_t \text{ known} \\ 0 & g \text{ running, no count, or not begun} \end{cases}$$

The minimum over a group's tools, because in a FIFO chain the downstream tool lags and the group ends with its slowest. A group with no counts holds at 0 until it ends (never a fraction made up from elapsed time). If every `ω_g` is 0, the groups count equally. Under the defaults, a two-group chain (pythia+rivet together, then yoda2root with `flash_fast`) at 500 of 1,000 events reads 0.05 + 0.90 × 0.5 = 50.0 %.

## A point, a stage, the run

- **A point with shards** (quorum `q`): $P_{\text{point}} = \min\!\left(1, \tfrac1q \sum_{\text{top } q \text{ shards}} P_s\right)$, the `q` most advanced shards (spares beyond `q` add nothing), and 1 once its merge is done. Its merge task is part of the `combine` stage, not of the point.
- **A stage** `S` (`pre`, `points`, `combine`, `post`, `stats`, `plot`, `report`, `pack`, `sync`): $F_S = \sum_{j \in S} e_j P_j \big/ \sum_{j \in S} e_j$, with `e_j` a unit's events (a point's for the `points` stage), or 1 for a unit without events. Failed, spared and cancelled units leave both sums: progress is of what will be done; their counts are shown beside.
- **The run**: $P = \sum_{S \text{ present}} W_S F_S \big/ \sum_{S \text{ present}} W_S$, `W_S` from `[errand.stage_weights]` (defaults: pre 0.05, points 0.85, combine 0.03, post 0.03, stats 0.02, plot 0.02, report 0, pack 0, sync 0). A stage the configuration does not run is absent and the rest renormalise. `pack` and `sync` weigh 0 by default: they are bookkeeping, and a run is "done" in the user's sense before its logs are packed; their tasks are still counted beside (`Count`) and named in the ETA's method while they run.
- **An internal task** (R6) reports its own progress through the status protocol, as a standard tool does: `stats` and `plot` the figures done of the figures planned, `pack` the files packed of its files. Its `C_j` is that one tool's `x/X`.
- **Discrete counts beside the fraction** (the research's warning: nine small points done of ten reads 90 % by count and 6 % by work): points, shards, tasks, events, each as `Count`.

The `method` text records the weights actually used, after renormalisation, e.g. `events-weighted; stages pre .056 points .944 (combine, post, stats, plot not run); task .05/.90/.05; chain pythia+rivet 1, yoda2root 0`.

## Rate

A worker samples its task's work done `x(t)` (events through its slowest counting tool) at each beat it sends. With `Δt` the monotonic time since the last sample and `r_t = Δx / Δt`:

$$m_t = \alpha_t r_t + (1-\alpha_t) m_{t-1},\quad m_0 = 0,\qquad \hat r_t = \frac{m_t}{1 - \prod_{i \le t} (1 - \alpha_i)}$$

with $\alpha_t = 1 - (1-\alpha)^{\Delta t / \Delta_0}$, `α = [runs] rate_alpha` (0.1) and `Δ_0 = beat_max`: the time-aware form, so a burst of throttled beats does not count as many samples. With regular beats it is exactly the request's bias-corrected EMA. Fewer than `[runs] rate_min_samples` (3): no rate shown.

- A foreman's rate: the sum of its computing workers' `\hat r`.
- The fleet's rate `R`: the sum of the foremen's.
- A tool's own rate: the same estimator on its own count.
- G21 b, if chosen: `r̂ = (x(t) − x(t − T)) / T` over `[runs] rate_window` seconds.

## ETA

- **A task**: $\eta_j = (X_j - x_j)/\hat r_j$ for the compute part left, plus nothing for wrap (measured as small); unknown without a rate or a total.
- **The run (tail-aware)**: $W_{\text{left}} = \sum_{j \text{ not done}} e_j (1 - P_j)$ over the `points` stage; $\eta = \max\!\left( W_{\text{left}} / R,\ \max_{j \text{ running}} \eta_j \right)$. The first term is the fleet draining the queue; the second the slowest task already running, which no fleet can shorten (the research's straggler finding).
- **Stated, not hidden**: the `Eta.method` says which term won, how many foremen the rate came from and how many are still pending in Slurm (not counted), and that later stages (`combine`, `post`, `stats`, `plot`) are not estimated until their first task runs: `points ETA 3h17m (tail: slowest running pth13); fleet 14.4k ev/s from 3 foremen, 1 pending; post, stats, plot after`.

## Beats

Throttled at the sender, on both edges:

- A beat is sent when `now − last ≥ beat_max` (5 s: liveness), or when something changed and `now − last ≥ beat_min` (0.5 s).
- A change inside `beat_min` schedules one trailing beat at `last + beat_min`, carrying the newest state: no change is lost, and a task finishing 1,000 events a millisecond sends two beats a second, not a thousand.
- Lifecycle facts (`Started`, `Commit`, `Failed`, `Cancelled`) are requests, not beats: sent at once, never throttled, never dropped.
- `.state` files are written every `state_every` (2 s) whatever the beats, and only when `seq` moved.

Health, on the parent's monotonic clock: `ok` (last beat within `beat_max × 2`), `slow` (within `lost_after`), `unheard` (past `lost_after`, Slurm not yet asked or says running), `lost` (Slurm says ended, or the process's `pidfd` fired).

## Keys (defaults in `schemas/defaults/`, overridable as said)

Every key this design adds, in one table, so each has one owner (the file named in the last column specifies its behaviour).

| Key | Default | Where set | Specified in |
|---|---|---|---|
| `[errand.stage_weights]` | pre .05 points .85 combine .03 post .03 stats .02 plot .02 report 0 pack 0 sync 0 | errand file, configuration | here |
| `[errand.task_weights]` | prep .05 compute .90 wrap .05 | errand file, configuration | here |
| `[errand.chain_weights]` | each tool 1; `flash_fast` tools 0 | errand file, configuration; `flash_fast` in a tool folder's `[tool]` | here |
| `[runs] rate_alpha` | 0.1 | machine.toml, heimdall.toml | here |
| `[runs] rate_min_samples` | 3 | machine.toml | here |
| `[runs] beat_min`, `beat_max`, `state_every`, `lost_after`, `lease`, `publish_every`, `orphan_after` | 0.5, 5, 2, 60, 120, 10, 1800 s | machine.toml (a slow filesystem wants larger) | here, 01, 02 |
| `[runs] tries`, `requeues` | 1, 5 | machine.toml, configuration | 01 § Failure modes, 02 (R4) |
| `[runs] busy_wait` | 60 s | machine.toml | 01 (R5) |
| `[runs] kill_grace`, `respawn` | 10 s, 3 | machine.toml | 01 |
| `[runs] workers` | `"process"` | machine.toml, `-D` | 01 (Q4) |
| `[runs] order` | `"finish_points"` (G19 a) | machine.toml, configuration | 01 |
| `[slurm.overseer] cpus` | 2 | machine.toml | 01 (Q3) |
| `[slurm] advertise`, `port` | unset: the hostname's address; an ephemeral port | machine.toml | 01 (R12) |
| `[logs] intensity` | `"standard"` | machine.toml, heimdall.toml, `[errand.logs]`, `-D`, `--intensity` | 03 |
| `[logs] packaging` | `"normal"` | as intensity, `--packaging` | 03 § Packaging |
| `[logs] flush_every`, `tool_tail` | 1 s, 100 lines | machine.toml | 03 |
| `[logs.<level>]` | the codec, levels and pack settings of each packaging level | `schemas/defaults/logs.toml`, machine.toml | 03 § Packaging |

Each weight table must have weights ≥ 0 and a positive sum (refused at planning otherwise). An unknown key is refused naming the nearest, as `[runs]` is today.
