# 06 · What was checked, and how

2026-12-22, commit `96532ef7`, Textual 8.2.8; the probes behind [05](05_Work_and_State.md) at `7e56cd5f`, whose newer commits touch no file of the app. The tree already held five deleted `.plans/` files and the untracked `audits/` and `research/`. This audit adds only its own folder.

## How

- **Read:** all of `framework/core/ui/` (pages, widgets, facts, style, themes); `core/cli/{app,runs,groups,parse}.py` where the app or a finding meets them; the app's and Watch's guide pages; design 34 and its ledger. Another audit of the same app, `astra-audit`, was read before the first version of this one was written. Nothing here rests on it: each finding stands on the reading or the run named beside it, and what overlaps was found again here.
- **Run:** the real `HeimdallApp`, driven headless by Textual's test pilot, in both themes, at 60×20, 80×24, 120×30, 150×46, 190×50 and 230×60.
- **Drawn:** the pictures come from Textual's own cell grid, so colours and cuts are the app's. The font is not the developer's.
- **Safe:** `tests/conftest_roots.set_roots` put work dir, records, registry and home in a scratch folder. Launches and asks to Runs were caught before they left the app. No build, download, remote command or real study.

The probes are in [evidence/probes](evidence/probes/). The first six were run again from there and gave the results below. Each takes under a minute (`parsex` in four parts, `0` to `3`):

```bash
cd .plans/audits/UI-audit/evidence/probes
export HEIMDALL_CHECKOUT=<this repo> HIMINBJORG_REAL=<Himinbjorg> PROBE_SCRATCH=<an empty folder>
taskset -c 0-5 nice -n 10 python beh.py    # with Himinbjorg's own Python
```

## Results

| Finding | Done | Seen | Probe |
|---|---|---|---|
| UI-01 | `r` first, on Run | `launch` given `heimdall run Decay/decay` | `beh` |
| UI-02 | key bar clicked from the line | `…02_pdfx`; `Decay/decayrp` | `beh`, `last` |
| UI-03 | `d`; `q` in a task's log; `ctrl+c` on a selection | the app left, all three; nothing copied | `beh`, `misc` |
| UI-04 | `enter` twice on Stop | `stop` sent | `beh` |
| UI-05 | Run again | `no errand file 'Demo/jets/01_single'` | `beh` |
| UI-06 | `prune`, `archive Demo --plan` | exit 0; `Do it` in the primary colour, also with nothing to prune | `last` |
| UI-07 | `y` before running; on Run | a newline copied, "copied"; nothing | `beh` |
| UI-08 | `e`, `esc`, `↓` | focus `None`, still `None` | `beh`, `misc` |
| UI-09 | `p`, then scroll keys | no movement until two `tab`s; 7 rows at 80×24, 26 at 150×46 | `last` |
| UI-10 | `i` at 80×24 | about → output | `last` |
| UI-11 | `s` on an ended Run | "Stop ?" | `misc` |
| UI-12 | `build --plan` in the scratch work dir | `build/flags.mk` written; the build itself refused, exit 2 | `last` |
| UI-14 | contrast of each drawn cell | 5 kinds of text under 4.5 light, 2 dark | `con` |
| UI-16 | row places as `↓` is pressed | 32 → 23; 72 rows for ten Runs | `beh`, `misc` |
| UI-23 | a failed Run's buttons | ten, the same as a done one's | `misc` |
| UI-25 | `/` on Runs; the title | nothing; `Past · 10` of 33 | `beh`, `misc` |
| UI-26 | a Run watched, then the picker sought | not displayed | `beh` |
| UI-30 | tab stops | 8, 10, 9 | `misc` |
| UI-39 | first press of `build --clean`, a planted `build/` | `rm -rf build`; all planted files gone | `buildx` |
| UI-40 | `prune --ye`, `adopt … --y` | the first press parses as `yes` | `parsex` |
| UI-41 | a command one second old | no Stop; there after a redraw | `life` |
| UI-42 | `q`, the command out of view / in view | left unasked, command goes on / asked, command ended | `life`, `quit` |
| UI-43 | another work dir's form, this one's Run typed | ran in `other`, header `work` | `life` |
| UI-44 | `events` edited; a file added | still 1,000,000; not listed | `ctx` |
| UI-45, 46 | another errand chosen; `sweep_runs = true` | both flags kept; 1 of 13 shown | `ctx` |
| UI-47–52 | real `.avro` logs, 41 later Runs | as written there | `watchx`, `reach` |
| UI-53, 54 | each window at 80×24, 60×20 | rows hidden, never reached or after one `tab` | `keys`, `reach` |
| UI-34, 36, 37 | the CLI at 80 columns | as quoted | `cli` |

The times in UI-32, and the frames behind [02](02_Look_and_Layout.md) and UI-27, came from scratch scripts that are not kept. They ran beside another session's test suite, so read them against each other and not as absolute numbers.

**By reading only:** UI-24, 28, 29, 31, 33, 35, 38. **Judgement, not measurement:** what a hand expects of a key, whether names are cryptic, and everything in [06](06_Direction.md). No user was watched.

## Tried, and found right or not proven

- **The app reads a line as the CLI does.** 1,280 random lines the CLI accepts, over 34 commands, given to argparse as typed and as the app would send them, gave the same values each time (`parsex`). Shortened flags, which that test left out, are UI-40.
- **100,000 lines of output** came in 8.7 s, with 0.6 s the longest freeze. No finding.
- **A late answer for an older line on Run** can only win if the readers' lock is taken out of turn. Not seen, so no finding.
- **Quitting with a command in view** asks, and ends it.

## Not checked

- **A real terminal,** tmux, ssh, a mouse in one, a screen reader, 16-colour terminals.
- **A live Run.** The live ones were fixtures: nothing here says how Watch behaves over hours or under Slurm. Site pages were seen only empty.
- **A full `run --plan` in the plan window:** the probe's shell had no `rivet` on its path, so another long command stood in. UI-09 is about the window, which is the same.
- **`clean`'s `Do it`:** it refused, for the same reason.
- **The rest of the codebase:** the request was the codebase, "particularly textual ui". This covers the app and the command line. The painter, web documents, statistics, runner, remote parts and C++ were not audited.
- **No pytest was run:** another session's was, and one at a time is the rule.

## Found on the way

- **Issue I-211 disagrees with the code and with V620.** It says the moved commands live on as hidden aliases until 2027-01-01; they are already refused (`heimdall where` exits 2). I-211 looks ready to close or to cut to what is left. Not changed here.
- I-167 (short commands import too much) covers the CLI's 0.3–0.4 s.
