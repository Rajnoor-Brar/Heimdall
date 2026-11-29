# P2: one look, one confirm

Verified when `--plan` is the only "say what it would do", `--yes` the only "do what you would ask", and `--list` only lists.

## P2.1 `--plan` everywhere · S
- **The sites at `fc70439`, after round 03:** `--dry-run` is run's alias (`:63`), `report`'s alias of `--list` (`:203`), `clean` (`:267`), `library` (`:349`), `cluster` (`:379`) and `build` (`:428`). Round 03 removes `records`, `migrate` and `deck`. Find any added since with `grep -n -- '"--dry-run"' framework/runner/cli.py`.
- **Acceptance:**
  - each becomes `--plan` (`dest="plan"`) with the help `"say what it would do; do nothing"`, and its handler reads `args.plan` (`grep -n "dry_run" framework/runner/*.py`);
  - `report --list` becomes `report --plan` (`dest="plan"`): its sources, sections and figures, nothing written;
  - `build --plan` passes `-n` to make, as `--dry-run` did;
  - `library prune` and `adopt` still only say what they would do without `--yes`, as today, so `library --plan` is the explicit form of the default. `--plan` with `--yes` is refused, as `--yes --dry-run` is today (`cmd_library`, `fc70439:3434`);
  - **no behaviour changes:** each command's default is today's.
- **Files:** `framework/runner/cli.py`, `framework/runner/report.py` (if it reads `args.list`), `framework/runner/library.py`, `framework/runner/cluster.py`, `framework/runner/complete.py`, `docs/reference/commands.md` (regenerated), and the tests using `--dry-run` or `report --list` (`grep -rln -- '--dry-run\|"--list"' tests/`).
- **Check:** `grep -rn -- '--dry-run\|dry_run' framework/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_library.py tests/runner/test_cluster.py tests/runner/test_report.py tests/runner/test_stack_build.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:** a parser test over every command that has `--plan`, each giving `plan=True`; `--dry-run` refused on each.
- **Blocked by:** P1.3.
- **Log:** a3e4f11. `--plan` on run, plot, stats, report, clean, library, cluster, build; `--dry-run` gone (build_stack.py's own kept, passed on). V415.

## P2.2 `--yes`, and `--list` only lists · XS
- **Found while planning:** `--yes` is already the one confirm. It is on `clean` (`:269`), `library` (`:348`), `setup --refresh` (`:397`) and `bifrost` (`:469`), and `image` asks nothing. `clean` asks on a terminal and refuses a non-terminal with the hint `--yes to delete, --dry-run to only list` (`cmd_clean`, `fc70439:3344-3349`). Records are always asked for by name, with `--yes` or without (`:3338-3343`), and that stays.
- **Acceptance:**
  - every hint naming `--dry-run` names `--plan` (`grep -rn "dry-run" framework/runner/`);
  - `--list` remains only on `recognise` (`:449`), where it lists. After P2.1 and round 03 no other `--list` exists;
  - a test pins the set of commands that take `--yes`, so a new confirm under another name fails it.
- **Files:** `framework/runner/cli.py`, `tests/runner/test_one_cli.py`.
- **Check:** `grep -rn "dry-run" framework/runner/` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_one_cli.py tests/runner/test_docs.py`.
- **Seam:** the test walks `cli.parser()`'s subparsers and asserts that:
  - the commands with `--yes` are exactly `{clean, library, setup, bifrost}`;
  - those with `--list` are `{recognise}`;
  - no option is named `--dry-run`, `--apply` or `--confirm`.
- **Blocked by:** P2.1.
- **Log:** a3e4f11. `--yes` is {clean, library, setup, bifrost}; `--list` is recognise's alone; seam `test_plan_is_the_one_look_and_yes_the_one_confirm`.
