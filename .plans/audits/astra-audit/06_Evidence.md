# Evidence, reproduction and limits

## Checkout and scope

- Revision: `41fb4971917cd8f392bf633a0ce22aab94818812`.
- Runtime: `/home/rajnoor/Himinbjorg/base/.pixi/envs/default/bin/python`; installed Textual `8.2.8`.
- Read the repository invariants, work and writing rules before recording findings. Used the requested brainstorming skill for alternatives; remained in stage 1.
- Searched the map for UI/app/watcher subjects; read `docs/live/overhaul-app.md`, then checked claims against code. Did not treat an inherited issue or design as proof.
- Read all page implementations in `framework/core/ui/screens/`, the app/frame, forms, pickers, chips, slots, rows, output, settings, command/request representation, errand/run facts and relevant style rules. Followed supporting paths into CLI build/parsing/report handling, configuration expansion and log reading/writing.
- Inspected relevant UI and dry-run tests. Did not audit every test, scientific backend, generated editor asset or C++ application.

Existing changes at entry were five deleted `.plans/` files and untracked `.plans/research/`. Final verification must preserve that state and add only this audit folder.

## How probes were isolated

Scratch: `/tmp/forge/scratch/astra-audit/`. The repository's `tests/conftest_roots.py:set_roots` placed fixture work, records, cache, settings and registries under that scratch area. Built stack paths were read, not rebuilt. The watcher fixtures were copied; no fixture/reference files were edited. The probes used `PYTHONDONTWRITEBYTECODE=1` and ran with the required CPU/priority limits.

Commands used for the checks:

```bash
source gjallarhorn.sh
PYTHONDONTWRITEBYTECODE=1 taskset -c 0-5 nice -n 10 \
  python /tmp/forge/scratch/astra-audit/sync.py

PYTHONDONTWRITEBYTECODE=1 taskset -c 0-5 nice -n 10 \
  timeout 90 python /tmp/forge/scratch/astra-audit/probe.py

PYTHONDONTWRITEBYTECODE=1 taskset -c 0-5 nice -n 10 \
  timeout 30 python /tmp/forge/scratch/astra-audit/extra.py
```

These scratch scripts were investigative harnesses, not repository tests or a permanent test suite. The scratch files may be removed by later cleanup; the observed results are retained in [observations.json](evidence/observations.json), and the key reproduction procedures are below. No normal product code was replaced to make an observed defect disappear.

### Execution outcomes, including failures

- **Synchronous probes: exit 0**, with a `sync_complete` record. They intercepted build subprocess/exec calls, used actual Avro serialization/readers, expanded real fixture configurations, and compared actual parser behavior. No scientific computation or build was dispatched.
- **First all-page headless harness: interrupted, exit 130.** Printed observations were captured by Textual rather than the shell log, so a revised harness wrote JSON directly to scratch.
- **Revised all-page harnesses: interrupted once (130), then timed out (124)** after recording the observations. The final bounded version recorded `output_finished` with child code 0 and no registered workers before hanging during cleanup. The cause of that cleanup hang was not established; it is not counted as a product finding.
- **First smaller harness: exit 1**, due to an audit harness mistake: `reference to undefined variable '$muted'`. The Mini app had not registered Heimdall's theme. Registered the themes and repeated the probe; no product change was made.
- **Corrected smaller harness: timeout, exit 124.** It recorded the About scrolling result, a real sleeping child without a Stop control, and a task-log append remaining invisible until manual load. The real child's `code` was still null at the sampled completion time. **This is not evidence of a successful subprocess-completion test.** A separate controlled async-child probe recorded code 0.
- **No pytest invocation.** `tests/conftest.py` has an autouse `the_scratch_work_is_built` fixture. Running the ordinary suite could build programs; that was not authorized for this audit. No full-suite, slow-suite or production operational verdict is claimed.

All timeouts/error outcomes above describe the diagnostic harnesses. Findings rely on the specific recorded observation plus the identified source path, not an assertion that those harnesses passed end to end.

## Reproduction procedures and observed values

### Preview and parser contracts — A01, A05, A19

A01: construct the `cmd_build` namespace with `tests=False`, `framework=False`, `plan=True`, `clean=True`, `configure=True`, `targets=[]`, `jobs=1`. Intercept `subprocess.run` to record argv and return code 0; intercept `os.execvp` to record argv. **Do not run these calls against a real work directory.** Observed order:

```text
make -C <scratch-work> --no-print-directory clean
make -C <scratch-work> --no-print-directory configure
make -C <scratch-work> --no-print-directory -j 1 -n all
```

A05: use the real fixture readers, with scratch fixture roots:

```python
sets = ["errand.sweep_runs=true"]
actual = configmod.load("Demo/jets", sets=sets).runs(None)
preview = errand_facts.read("Demo/jets", sets=sets)
# actual: 13 configurations
# preview.chosen: 'single'; len(preview.points): 1
```

A19: pass each line through `commands.parse(known['run'], text)`, then compare `core.cli.parse.parse` on its original argv and on `Line.argv()`; catch parser exits rather than running any command:

```text
--rerun=false: original exit 2
UI argv: ['run', 'Demo/jets', '--rerun', 'false']
UI argv accepted: configuration='false', rerun=True

-Derrand.events=10: original accepted
UI unknown: ['-Derrand.events=10']
```

### UI state and reachability — A02–A11

Created `HeimdallApp` with the real CLI metadata/candidates, fixture records and `live=False`; manually ticked/settled where needed. At 80×24, visited all nine pages. At 150×46, captured Run, Runs, Results and Sites. No real user work directory was opened.

| Probe | Observation | Qualification |
|---|---|---|
| Running Plot → Rank tab | hidden child going=true; mounted Outputs going=0 | `Child.process` held a harmless process-state stand-in; no real Plot ran |
| Escape from PlanScreen | child still going=true; modal absent; mounted Outputs going=0 | Same process-state seam |
| Change a retained command target | command names another fixture Run; retained cwd remains other-work | Execution directory established by source; nothing ran in it |
| Quit under unrelated AskScreen | `leave_with` called with one operation | Callback intercepted; no process signaled |
| Long confirmation | question x=2,width=109; answers x=114,width=1 | Actual Textual layout at width 80 |
| 200 ownerless staff rows | End/PageDown/Down leave scroll 0, maximum 189 | Actual keyboard dispatch and scroller state |
| Methods at 80×24 | methods=true; header unchanged | Actual Watch header renderer |
| Old preview callback | events=200 in command; events=100 in card | Deliberately injected callback; not a timed race reproduction |
| Starting async child | going=true; Stop answers hidden/empty | Controlled async child; source lacks start-transition redraw |
| Starting real sleep child | same missing Stop control | Harmless process; harness completion unproven |
| About reference | 51 lines; last example at 14; scroll 0, maximum 34 | Standalone Output with actual About generator |

For A07, the test question was:

```text
Stop Assignment/very_long_errand_name/01_long_configuration_name?
What runs now finishes, nothing new starts.
```

It was supplied as one normal confirmation string. The full identity and effect could not fit the horizontal question/answers allocation.

### Log completeness — A12, A15

A12 used actual `.avro` files and `staff_logs`, with a synthetic `tool.line` record at error criticality. First exposed timestamp 200 in one staff file. After reading it, exposed timestamp 100 in another file. The first run recorded:

```text
initial:     ['first visible']
incremental: []                    # since=201
full:        ['delayed error', 'first visible']
```

Later repetitions reused the scratch file, so their initial full read already included the older record. The retained observation uses the first fresh-file result. This proves the threshold drops an older newly visible record; it does not measure a production clock offset.

A15 opened a scratch plain tool log containing `first line`, then appended `new line`. The mounted TaskLogScreen did not update during the probe. Calling `screen.load()` made the line visible. Source confirms there is no periodic load or refresh binding. This probe did not wait for a production-sized log or test remote filesystems.

## Visual evidence

- [Run at 80×24](evidence/run-80x24.svg)
- [Long confirmation at 80×24](evidence/confirm-80x24.svg)
- [Empty Sites at 80×24](evidence/sites-80x24.svg)
- [Run at 150×46](evidence/run-150x46.svg)
- [Results at 150×46](evidence/results-150x46.svg)

Exported from Textual; selected SVGs were rasterized locally with ImageMagick and inspected. Raster font substitution can differ from a real terminal. The findings use cell geometry/source as well as images. The headless exports are monochrome in this environment: **no theme contrast/accessibility compliance claim is made**. Neither a real SSH terminal nor a screen reader was tested.

## Inherited claims rechecked

| Claim/source | What this checkout establishes |
|---|---|
| I-187 says report init can write under plan | Current `drawing.py:72` rejects `--init` plus `--plan`; `test_plan_writes_nothing.py` has a specific test. Do not repeat the old report defect as current. A01 is an additional build-preview defect. |
| I-190 names `LiveView.render` and narrow terminal truncation | Current audited UI uses Textual, so its old line references do not prove today's defect. A07/A08/A11 have new evidence. |
| Live app doc says a tool without total is a spinner | `tool_rows` uses no-total/count/nothing-counted text rather than a spinner. Not a functional defect by itself; prefer an honest indeterminate indicator over fabricated progress. |
| Virtualized rows are fast | Source and existing tests support avoiding off-screen row rendering. They do not prove bounded log reads, retained output or end-to-end latency; A18 separates these concerns. |

## What remains unproven

Natural frequency of preview races; child fate after every real shutdown/detach route; prolonged periodic refresh under load; log-reader latency on NFS; multiple simultaneous real launches; SSH/Slurm/site operations; Unicode cell widths in actual terminals; screen-reader usability; user-study completion times. Closing checks deliberately require these where relevant.

This audit supplies source findings for a design decision. It is neither implementation approval nor a clean operational bill of health.

## Final artifact checks

Validated all seven audit pages: 20 A-findings and six R-recommendations, with closing checks and issue-overlap fields; priority totals 7 P1 / 13 P2 for A-findings; 27 relative links resolved; five SVGs parsed; 30 retained observation records parsed. Every page is below 12 KiB. Named source paths and line bounds were checked. `git diff --check` reported no errors; tracked product-code/test/doc/config diffs were empty. Only the requested audit folder was added; the pre-existing working-tree changes remained.
