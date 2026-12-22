---
id: guide-failures
summary: what to do when a point fails, and what each common refusal means
code: framework/core/execution/point.py, framework/core/execution/sizing.py, framework/core/errand/config.py
---

# When something fails

The other points go on; the statistics and pages wait, since the Run is not whole. `heimdall runs <A>/<E>/<R>` and the app name the point and the tool to blame. Then:

1. Read what it said: `heimdall log <A>/<E>/<R>/<point>` prints the point's tries and its tools' lines, `…/<tool>` one tool's; `enter` on the point does it in the app. A failed tool's last lines are always kept; for everything a tool says, run again with `--log-intensity verbose`. `heimdall show <A>/<E>/<R>[/<point>[/<tool>]]` prints what the record claims, running and checking nothing.
2. A product that failed its checks keeps its `.partial` name, and the point has no `.complete`, so it runs again next time.
3. *"rivet analysed N events; the producer wrote M"*: the chain broke mid-stream. Look at the generator's log first.
4. *"… was silent for 300 s, since 20:29 (integrating; last line: "…")"*: a stall. Raise `stall_after` if it is legitimately quiet.
5. Fix it, then `heimdall run … --points <that point>`. Complete points are skipped anyway.

More to look at: `--plan` shows exact argv and cards; the failed point's folder, `records/<A>/<E>/<R>/points/<point>/`, is kept whole, with `commands.sh` to run a tool by hand; `--keep work` keeps a finished one's; `provenance.json` records every binary and card.

`heimdall run` exits 0 once launched, and 2 when refused (nothing ran). With `--wait` it exits 0 when everything is done, else 1. The same command takes up what is missing.

## Common refusals

| Message | Means |
|---|---|
| `[quantities.X] is set but no tool in this chain consumes it` | nothing would change with X: give it a `to`, or drop it |
| `'delphes' cannot read a FIFO` | put Delphes in a later group, so it reads a file |
| `FIFO 'x' connects A and B across groups` | put A and B in one group, or use a file |
| `'photo_eic' does not declare the option X` | the option is not in the analysis's `.info` |
| `the PDF set 'X' is not installed` | `lhapdf install X` |
| `'…' is TLatex; labels are LaTeX` | write the LaTeX the hint gives |
| `base config not found` | the card is not beside the errand file naming it; write `./path` for elsewhere |
| `$HEIMDALL_APPS/App_Pythia.exe is not built` | `heimdall utils build --framework` |
| `cause oom` | the kernel killed the tool for its memory: fewer workers (`[local] workers`), or more memory asked of Slurm |
| `cause requeues` | the worker or node holding the task was lost again and again |
| `not inside a work dir` | `cd` into one, or `heimdall utils setup <dir>` |
| `unknown key 'evnets'` (or another key, table or section) | the file names a key its table does not have: the hint guesses a near one or lists the known keys ([keys](../../reference/keys.md)) |
| `inputs changed since configuration: heimdall run … configures it again` | a point's cards or binaries changed between the launch and its start (cause `changed`, no tool blamed): run the command again |
| `'X' is set twice in one card` | one key in two lines of a card its tool reads in any order: keep one |
| `… made from other inputs; running would overwrite them` | your configuration changed under a serial you set: bump it, or `--rerun` |
