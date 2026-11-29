# P1: one override, one keep, one plain

Verified when the override is `-D KEY=VALUE`, declared once; `rank` picks sets with `--sets`; `--keep` is the one keep flag; `--plain` is only global.

## P1.1 `-D KEY=VALUE` · S
- **Acceptance:**
  - `add_overrides(parser)` in `cli.py` declares `-D`/`--define KEY=VALUE` (`action="append"`, `default=[]`, `dest="overrides"`) with one help: `"override one value for this command (repeatable), in the file's own names: -D errand.events=100"`;
  - every command that took `--set KEY=VALUE` at `fc70439` calls it: `run` (`:87`), `plot` (`:147`), `stats` (`:156`, suppressed there; round 04 gives it a help), `status` (`:229`), `clean` (`:268`), `check` (`:276`) and `cluster` (`:373`). `migrate`'s (`:255`) and `score`'s (`:176`) are gone in round 03;
  - every reader of `args.set` reads `args.overrides`, and every internal argv builder that wrote `--set` writes `-D`: `cmd_reproduce`, `_with_option`, the queue's and the cluster's relaunch argv (`grep -rn '"--set"' framework/runner/`);
  - `--set` is unknown on every command.
- **Files:** `framework/runner/cli.py`, `framework/runner/cluster.py`, `framework/runner/complete.py`, `framework/runner/config.py` (if it names the flag in a hint: `grep -n "\-\-set" framework/runner/config.py`), `docs/reference/commands.md` (regenerated), and every test passing `--set` (`grep -rln -- '"--set"' tests/`).
- **Check:** `grep -rn -- '"--set"' framework/runner/ tests/` prints nothing; `grep -c 'def add_overrides' framework/runner/cli.py` prints `1`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_flags.py tests/runner/test_layers.py tests/runner/test_complete.py tests/runner/test_docs.py tests/runner/test_cluster.py`.
- **Seam:** a parser test over each command for `-D a=b -D c=d`, giving `overrides == ["a=b", "c=d"]`; `--set a=b` refused.
- **Blocked by:** round 04's close.
- **Log:** 1c8ee7b. `add_overrides` in cli; config, cluster, record, complete renamed; tests' Namespaces `overrides=`. `rank` has `allow_abbrev=False` so `--set` is not `--sets`. Check: fast suite green.

## P1.2 `rank --sets` · XS
- **Acceptance:** `rank`'s `--set SET` (`dest="set_name"`) becomes `--sets NAMES` (comma-separated, `dest="draw_sets"` as `plot`'s), and `rankcmd` ranks each named set. One name behaves as today.
- **Files:** `framework/runner/cli.py`, `framework/runner/rankcmd.py`, `tests/runner/test_rank_cli.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_rank_cli.py tests/runner/test_docs.py`.
- **Seam:** `rank AER --sets a,b` on a scratch statistics tree with two sets prints both. `--set a` is refused.
- **Blocked by:** P1.1.
- **Log:** 1c8ee7b. `rankcmd.tables_of` takes comma-separated sets.

## P1.3 One `--keep`, one `--plain` · S
- **Acceptance:**
  - `--keep WHAT` is already the one keep flag on `run`, `plot` and `cluster` (`fc70439:111`, `:144`, `:375`), each with its own help. `add_keep(parser)` declares it once, on those three and on `stats`. Its help lists the words `logs`, `journal`, `work`, `cache` and `style` (round 04's), and says which commands use each. A word a command does not use is refused by that command: `"--keep style is plot's"`;
  - `--logs` and `--journal` stay as shorthands for `--keep logs` and `--keep journal`, under the standing decision;
  - `--plain` is declared on the top parser alone (`fc70439:56`). `parse` already strips a `--plain` typed anywhere and sets it for any command (`parse`'s `plain = "--plain" in argv`), so each command's own declaration is redundant and is deleted: `run` (`:104`), `reproduce` (`:263`), `watch` (`:282`, if round 01 left it) and `runs` (`:324`);
  - `runs --plain`'s help said "no colour or links". The top parser's help becomes `"plain lines: no live view, no colour, no links (any command, anywhere)"`, so its meaning is kept.
- **Files:** `framework/runner/cli.py`, `framework/runner/complete.py`, `tests/runner/test_keep.py`, `tests/runner/test_runs.py`, `tests/runner/test_complete.py`.
- **Check:** `grep -c -- '"--plain"' framework/runner/cli.py` prints `2` (the top parser's declaration and `parse`'s test; the argv builders write `"--plain"` too, so the count is checked by reading each hit, written to the log); `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_keep.py tests/runner/test_runs.py tests/runner/test_complete.py tests/runner/test_docs.py`.
- **Seam:** a parser test: `parse(["run", "X", "--plain"])` and `parse(["runs", "--plain"])` each give `plain=True`, and `--keep logs,work` gives both words.
- **Blocked by:** P1.2.
- **Log:** 0f5cd8a. `add_keep`, `KEEPS`; `_ask_keep` refuses another command's word (`--keep X is <owners>'s`) and never hands style to `paths.ask_keep`. V414.
