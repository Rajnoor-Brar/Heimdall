# Round 10 · The measurements (step 0.1)

Taken 2026-11-15, 11:31–11:32, on the lab PC at `abe614f`, the stack sourced (`source gjallarhorn.sh`), each call once to warm it and then three times under `taskset -c 0-5 nice -n 10`, timed by `date +%s%N` around it, its output to `/dev/null`.

**The machine's load:** `uptime` gave a load average of 23.3–24.4 before and after (other work, not this session's: no test or build of this session ran). The design's figures were taken on 2026-11-14 at a load not recorded.

## The calls

| Command | Now (ms) | The design's (ms) | Difference |
|---|---|---|---|
| `python3 -c pass` | 35, 49, 35 | 16 | ×2.2–3.1 |
| `heimdall where` | 341, 324, 330 | 197–301 | +23 to +144 |
| `heimdall runs` | 346, 343, 355 | 204–245 | +98 to +151 |
| `heimdall __complete heimdall run ''` | 307, 309, 303 | not measured | (R5) |

## The imports

`python3 -X importtime framework/bin/run where`, once to warm and three times, the cumulative column (ms):

| Import | Now | The design's | Difference |
|---|---|---|---|
| `runner.cli` | 160, 167, 169 | 87 | ×1.8–1.9 |
| `runner.cluster` | 74, 79, 78 | 45 | ×1.6–1.8 |
| `runner.tools` | 39, 42, 42 | 27 | ×1.4–1.6 |
| `runner.config` | 20, 22, 22 | 15 | ×1.3–1.5 |
| `runner.setup` | 21, 22, 22 | 9 | ×2.3–2.4 |
| (`urllib.request`, `http.client`, under `runner.setup`) | 20–21, 17–18 | not split | |
| `pathlib` | 17, 16, 17 | 10 | ×1.6–1.7 |

## What it says

Every trivial call is over 300 ms warm (`where` 324–341, `runs` 343–355): by the plan's milestone the design's bar is crossed, so step 1.1 is not written and the round stops here for the developer.

The load is a likely cause, and these figures cannot separate it from the code: the bare interpreter (`python3 -c pass`) is 2.2–3.1 times the design's figure, and every import 1.3–2.4 times, by about the factor the calls grew. Since `e6c695a`, `cli.py`'s top imports `contextlib`, `runner.configure`, `runner.progress` and `runner.serials` too (`git diff e6c695a HEAD -- framework/runner/cli.py`); by `-X importtime`, three times, they add 0.5–0.7, 2.8–4.6, 0.1–0.2 and 0.6–0.9 ms (each counted where it is first imported), about 4–6 ms of `runner.cli`'s growth of 73–82 ms. Measured on an idle machine, the calls may fall back under 300 ms, which this round cannot know.

Imports are about half of a call now, as then: `runner.cli`'s 160–169 ms of 324–355 ms.
