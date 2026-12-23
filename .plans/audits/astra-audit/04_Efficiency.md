# Efficiency and maintainability

## A17 — Catalogues and errors become stale within a long-lived session

**P2 · confirmed by reading · overlap: none identified.**

Run loads its errand inventory on mount; entering the page only focuses the existing picker (`screens/run.py:134`, `:141`, `:287`). There is no exposed reload action for adding or fixing an errand externally. Sites captures its names/choices in `__init__` (`screens/sites.py:84`). Its later `look()` refreshes cards but does not reconstruct those choices. Worse, after `self.wrong` is set, subsequent looks choose an empty list without retrying `sites_facts.every()` (`:109`). Fixing the underlying configuration cannot recover that path within the session.

The result is restart-as-refresh for normal editing workflows. The UI can also have fresher site cards than its fixed-value form chips.

**Improve:** add an explicit Refresh command with scope and last-read state, plus invalidation after relevant app operations. Re-read site names and choices together. Retain last-good data during a transient failure, display the error, and allow retry. Use filesystem-change detection only where its added complexity is justified.

**Closes when:** creating an errand, fixing an invalid site file and adding a site become visible without restarting. A transient read failure recovers; the picker, cards and valid form choices agree.

## A18 — Virtualized rendering masks unbounded reads and retained data

**P2 · confirmed algorithmically by reading; wall-clock/memory impact not benchmarked · overlap: related to [I-288](../../Issues.md), no identical issue found.**

`WatchPage.tick` synchronously reads state and staff logs on the UI event loop, even when showing foremen or points (`screens/watch.py:270`). `staff_logs` scans files; `read_avro` reads each whole file into memory and decodes blocks before filtering by timestamp (`logging/read.py:30`). The timestamp argument is not an incremental disk cursor. `self.lines += found` grows without a bound, and `draw_log` rebuilds the complete reversed list.

Command output is also retained in both `Child.lines` and `Said.lines` without a bound (`child.py:44`, `:80`; `widgets/output.py:157`). `Log(max_lines=20000)` limits only the visual widget, not either retained list. Switching back clears and rewrites output from the retained history; resizing does not reflow already folded lines (`widgets/output.py:71`, `:107`).

These are concrete scaling properties, not a measured claim that today's ordinary runs are slow. The row virtualization test proves limited rendering work, not limited I/O or retention.

**Improve:** consume appended log blocks off the UI loop with per-file cursors; cache unchanged state; bound in-memory tails and page older history from disk. Read expensive detail when requested. Keep output once in an operation-owned store, with a view window and full export. Reflow from raw lines on width changes, not from permanently folded fragments.

**Closes when:** benchmark startup, idle refresh, append refresh, resize and key responsiveness with large synthetic logs. Unchanged logs incur near-zero reread work; append processing scales with new data; in-memory retention plateaus. Report measured p50/p95 latency and memory, including runs with no errors. Set budgets before implementation rather than claiming performance from row counts.

## A19 — The second command parser changes CLI meaning

**P2 · confirmed by executing both parsers without executing commands · overlap: none identified.**

Although argument metadata comes from argparse, the app implements its own parse/compose/Given grammar (`commands.py:203`, `given.py:99`). It does not retain all argparse semantics.

Two concrete results:

| Typed line suffix | CLI parser | UI interpretation |
|---|---|---|
| `Demo/jets --rerun=false` | Rejects, exit 2 | Rewrites to `Demo/jets --rerun false`; argparse then accepts configuration `false` with rerun enabled |
| `Demo/jets -Derrand.events=10` | Accepts the attached short-option value | Places it in `unknown`, so the form warns that the command has no such option and does not model the override |

The first can turn invalid input into a different request. The second makes a valid expert command disagree with its form and preview. This undercuts the promise that the shown line is authoritative.

**Improve:** choose one semantic request representation and one validation boundary. The raw command editor may preserve incomplete text while typing, but must not silently normalize invalid syntax into a valid action. Give forms parsed semantic values; generate argv only from a validated request. Test semantic equivalence against the CLI, not only UI parse/compose round trips.

**Closes when:** attached short values, `--flag=value`, optional and repeated values, negative values, `--`, quoting and invalid combinations agree with argparse in meaning or rejection. Unknown/invalid input cannot dispatch as a changed request. The two examples above become regression cases.

## A20 — Existing UI checks protect components better than complete working journeys

**P2 · confirmed limits in inspected tests; recommended verification change · overlap: [I-131](../../Issues.md) for manual completion checks and [I-190](../../Issues.md) for width coverage.**

There are valuable tests for page opening, retained selection, chips, state snapshots, asks and stable rendering. However, `test_every_page_opens…` checks that a page is displayed and has width; it does not prove its controls fit or can be reached (`tests/core/ui/test_pages.py:70`). The snapshot fixtures cover Watch at two sizes, not the no-site and long-confirmation cases found here (`test_watch.py:66`). Main test helpers disable periodic refresh (`test_pages.py:53`, `test_watch.py:43`). The dry-run test's command matrix omits `utils build --plan` and its preliminary flags (`tests/core/cli/test_plan_writes_nothing.py:55`).

These checks are insufficient evidence for the user journeys this audit broke. This is not a claim that the whole test suite is poor or that no other coverage exists.

**Improve:** make the closing checks in A01–A19 the boundary tests for future work. Add a small journey suite with real harmless children and isolated files: choose work → preview → launch → monitor → inspect result; switch scope during an operation; recover from changed/missing files. Assert focus, reachable controls, scope, process state and visible results. Keep component tests for cheap diagnosis.

**Closes when:** each critical journey works with only a keyboard at 80×24 and a larger size, with refresh enabled and subprocess lifecycle asserted. Snapshot checks must fail when an actionable control leaves the viewport. Full-suite results should be reported separately from this focused evidence.
