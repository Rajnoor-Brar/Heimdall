---
id: live-serial-question
summary: a Run of this baseline with other points asks o/n/q in configuration; --overwrite, --new-serial; o removes at acceptance
affects: errand-file, run-flow
---

**Now holds:** The question (`serials.approve`, in configuration: `build_plans` with `ask`, which `heimdall run` and a `heimdall cluster` submission give and `--plan`, `--why`, `--only plot`, `--show-config` and a dry run do not; after `choose`, before anything runs, queues or detaches; a sweep asks each configuration's in turn). On a terminal (`sys.stdin.isatty()`) it prints:
```
serial: 03_default has this baseline, with other points
  12 more:   NNPDF31lo_pt40, NNPDF31lo_pt60, NNPDF31lo_pt80, NNPDF31lo_pt100, … (12)
   4 fewer:  CT14lo_pt80, CT14lo_pt100, CT14lo_pt120, CT14lo_pt140 (4: 3 pooled, 1 its own; 4 complete)
o  overwrite 03_default: remove the 4, append the 12
n  a new serial: 04_default (append_last)
q  do not run
[o/n/q]
```
one list when there are only more or only fewer, a list cut at four names then `… (N)`, and asks again on any other answer. `o`: the run goes into `03_default` (`serial: overwriting 03_default: 4 removed, 12 appended`), the 4 removed at acceptance (`configure.commit`, by `configure.remove_points`) before anything executes: a pooled point's two links (`library.unlink`; its library entry and other Runs' links stay), the Run's own point's records, results and logs; either's `config/<name>/` and its line in `points.json`; the plot documents and `statistics/` are remade by the run's plot stage. `n`: a new number by `auto_mode`, the Run untouched. `q`, Ctrl-C or the end of input: nothing runs, nothing is written, `not run: cancelled`, exit 0; on a sweep, none of it. No terminal: `n`, said: `serial: 03_default has this baseline, with other points (12 more, 4 fewer); no terminal to ask: a new serial, 04_default (--overwrite to overwrite)`. `--overwrite` or `--new-serial` on `heimdall run` answers it anywhere (`… a new serial, 04_default (--new-serial)`); both together are refused, and either for a configuration with an integer serial. `--plan` asks nothing and says `serial: 03_default has this baseline, with other points (12 more, 4 fewer): heimdall run asks; --overwrite or --new-serial answers it (planned here as a new serial, 04_default)`. A worker asks nothing: its argv carries the answer and `--serial-seen` (the first 16 hex of the sha256 of the Run's point names as configured, `serials.seen`), and a worker whose Run's `config/` holds other points by its start refuses: `serial: 03_default changed since it was configured: heimdall run <config> asks again`. Changed points (above) are not listed in the question; an `o` says them after it, as a matching Run does.

**Decisions:**
- **V338** The question is asked in `build_plans`, between `choose` and the plan, so the plan is the answer's (its folders, its complete points); `configure` carries the answer (`Configured.answer`) to the worker's argv and `commit` does the removal.
- **V339** An answer given (a flag) where no question is asked is no error: a command line that answers it in advance runs alike whether or not the Run has other points.
- **V340** `--serial-seen` fingerprints the Run's `config/` points as written at acceptance, so the worker refuses only when another command rewrote the Run between acceptance and its start.
- **V341** The question lists no changed points: they run again in place on `o`, and are said by the line a matching Run says.

**Stable pages need:** [errand-file](../stable/guide/errand-file.md): the question, its answers and `--overwrite`, `--new-serial`. [run-flow](../stable/internals/run-flow.md): the answer in the worker's argv and `--serial-seen`.
