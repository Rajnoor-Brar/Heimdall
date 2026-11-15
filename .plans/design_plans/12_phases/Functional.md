# 12 · Functional spec

## 1 · What you see · closed 2.1

```
$ heimdall run <config>
configuring <A>/<E> · default: 480 point(s) … 2.1 s
serial: 03_default has this baseline, with other points
  12 more: …
[o/n/q] o
configured: <A>/<E>/03_default (12 to run, 468 complete) · [2] 20261114-101500-pc-1a2b
<the watch view, as today; d leaves it running>
```
- **Everything before `configured:`** is configuration: a refusal, a typo, a question, all there, before anything runs or detaches.
- **`--detach`** prints `configured:` and returns. **`--queued-to N`** prints `configured: … queued after [N]` and returns.
- **A sweep of runs:** each configuration is configured in turn (each question asked), then `configured: 4 run(s): [2] … [5]`, and the first executes.
- **`--plan`**: configuration, printed, and nothing written: no records, no entry.

## 2 · What configuration writes · closed 2.1

| Written | When |
|---|---|
| the Run's `config/` (11 §4: snapshot, baseline, a folder a point) | on acceptance |
| the removals a question's `o` asked for (11 §2a) | on acceptance |
| the live entry in the registry (`runs/<id>.json`), state `live` or `queued` | on acceptance |
| nothing | on a refusal or `q` |

## 3 · What execution does · closed 3.1

- It starts from the Run's `config/`, never from `configs/`. An edit to the config after `configured:` reaches the next run, not this one.
- It checks each point that configuration did not (P2) at the point's start; a bad card fails that point, named, as a tool's failure does.
- A point whose inputs changed since configuration (a binary rebuilt) is not run: `inputs changed since configuration: heimdall run <config> configures it again`.
- Queue, detach (`d`), dispatch, watch, stop, pause and resume act here, as today.

## 4 · How long configuration takes

The target: under 3 s for 480 points on the lab PC, about 0.5 s for 10. `configuring … N s` names the time, so a slow config shows.
