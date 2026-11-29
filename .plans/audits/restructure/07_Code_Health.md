# 07 · Code health: file size, recomputation, dead code, chains, boilerplate

Source: `Prompt.md`: code health, quality, efficiency, modularity; "recalculating, rederiving or re-querying values that are better cached"; "a single file that contains too much"; "dead code"; "long conditional chains"; "repetitive patterned or boilerplate blocks". Stage 1, read at `fc70439`. The hard rules applied are one responsibility a file, readable by a junior engineer, and one rhythm for one kind of work.

## Findings

### 7.1 Fifteen files hold more than one job · high · confirmed by reading · closed 11/P2.6 (bars.py LEFT)
Counted with `wc -l` over `framework/` (71 Python files, 37,448 lines):

| File | Lines | Its jobs |
|---|---|---|
| `runner/cli.py` | 4,333 | the parser; 41 commands' handlers; run orchestration (`run_one`); the queue (`queue_run`, `wait_turn`); detaching and following workers; signals; `[heimdall]` flags; migrate front ends |
| `runner/plot.py` | 2,471 | style layers; page building (`_pages`, 272 lines); Paint calls; the statistics pass (01); compare, sheet, metric figures; `heimdall overlay` (`files`) |
| `runner/report.py` | 2,470 | recipes; sources; sections; layout; LaTeX writing; HTML writing; drawing its own figures |
| `runner/config.py` | 2,072 | reading, imports, presets, vars, the rename layer (06, 6.1), and a hand checker per table (6.2) |
| `runner/migrate.py` | 1,720 | rewriters (06, 6.1: deleted) |
| `runner/tools.py` | 1,718 | tool folders, cards, argv, connections |
| `runner/house.py` | 1,233 | `runs` listing, `show`, `ls`, `status`, `explain` |
| `stats/ranking.py`, `runner/plotdoc.py`, `plot/figures/bars.py`, `runner/record.py`, `runner/sweep.py`, `runner/execute.py`, `runner/runs.py`, `runner/watch.py` | 822–1,156 | each two or three |

**Overlaps** I-35 (session module), I-50 (subpackages), I-42. This audit adds the cuts its other files make: `stage/{points,plot,stats,report}.py` (01), `queue.py` out of `cli.py` (03), `config/check.py` from the schema walk (06, 6.2), `report/{tex,html}.py`. **Check:** no file over 800 lines without a sentence in its docstring saying its one job; `test_imports`' ranks still hold.

### 7.2 Cheap things are derived again; the dear thing is the bar graphs · low · confirmed by reading · closed 11/P3.1
Derived again on each call, with no cache: `plot.base_style()` reads and parses `base.toml` (`plot.py:205-211`); `house_style()` reads and checks both `style.toml` files (`:382-395`) and `errand_style` calls it (`:398-406`); `figures(errand)` rebuilds its list 14 times (`:130`); `cli._options()` builds the whole parser each time it is called (`cli.py:3873`); `stop -i` asks every watch socket twice, in `running_at`'s `run_ref` and then in `cmd_stop`'s `live_runs` (`cli.py:2727-2771`, `1624`). None sits inside a per-page loop (`plot.py:1007`, `1266`, `2005` are per drawing or per set), so each costs milliseconds. The cost a user feels is the bar graphs, 317 s of 334–368 s (I-168), and the parser and imports, about half of a 300 ms short command (I-167). **Proposed:** `functools.cache` on `base_style` and `house_style` keyed by the files' mtimes; `figures` once per drawing; the rest left. **Overlaps** I-42 ("one `_cached` helper"), I-167, I-168. **Check:** a profile of `heimdall plot RUN --plan` shows `base.toml` read once.

### 7.3 No top-level definition is unreferenced · info · confirmed by running · closed 11/P4.1
A sweep (a throwaway script) over every module-level `def` and `class` in `framework/`, counting each name's whole-word uses in the framework beyond its own definition: none has zero. Calibrated on `wait_turn`, used, found 7 times in `cli.py`. String dispatch (render.py functions called by name, `tools.py:100`) and plugins loaded by path were not ruled out one by one, so a name used only by a test or a string is not proven used. What is dead in practice is the legacy layer (06, 6.1) and the retired commands (02, 2.1): reached only by old input. **Check:** after 6.1, the same sweep, and `vulture framework/ --min-confidence 80` if installed (not here).

### 7.4 Long chains where a table says it · medium · confirmed by reading
- `cli._main`: 42 `if args.command ==` branches (`cli.py:4186-4333`; 02, 2.7).
- `config.check_plot`: 25 `if kind …` branches over the figure classes (`config.py:1960-2072`; 06, 6.2; I-42).
- `plot._draw_stage`: three branches on `stats` and `[stats]` choose how to measure (`plot.py:1903-1908`; 01).
- `cmd_plot`: six refusals between its flags before it dispatches (`cli.py:2198-2219`; 02, 2.2).
- `cli.offered` and `act_on`: a chain of states, then a chain of keys (`cli.py:2973-3039`), which 03's verb table makes one table.
**Check:** each named function has its cases as data, and its tests unchanged.

### 7.5 `getattr(args, …)` instead of a request · medium · confirmed by reading
126 `getattr(args, "…")` in `cli.py`, and handlers that forge `argparse.Namespace` to call each other (`act_on` → `cmd_watch`, `cmd_stop`, `cli.py:3032-3036`). An option added to one command and read in a shared path breaks every forged caller. Already I-35 (a frozen `RunRequest`). **Check:** `grep -c 'getattr(args' runner/cli.py` under 10, and no `argparse.Namespace(` outside the parser and tests.

### 7.6 Boilerplate · low · confirmed by reading
The run reference's help twelve times (02, 2.5); `--set KEY=VALUE` declared seven times with seven helps; each listing's `--plain`, `--json` declared by hand per command (I-37); the error-or-hint shape repeated for "a cluster submission", "another PID namespace", "a newer Heimdall" in four handlers (`cmd_stop`, `running_at`, `set_jobs`, `dispatch_run`). One `refuse_unreachable(entry)` covers the last. **Check:** each named text once in `cli.py`.
