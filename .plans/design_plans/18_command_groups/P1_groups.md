# P1 The groups

The commands placed in `utils` and the `u-` groups ([00_Plan](00_Plan.md)'s table). The old names stay as hidden aliases.

## Context (read 2026-12-01)

- **One parser, read by hand.** `cli_parse.parser()` (`cli_parse.py:88`) adds every command to one subparsers action. `cli_parse.parse` (`:513`) does not let argparse choose the subcommand: it takes `argv[0]`, and runs that command's parser with `parse_intermixed_args` on the rest. Then it sets `args.command = argv[0]`. A group is therefore one more word read here: when `argv[0]` is a group, the command is `argv[1]`, and `args.command` stays the command's own name.
- **`args.command` is a key throughout.** `cli.HANDLERS` (`cli.py:397`), `cli_parse.KEEPS`, `cli.py:43–72`'s hints, and `HEAD_TO_HEAD`. Keeping the command's own name in it changes none of them.
- **Passed on as typed:** `PASSED_ON = ("stack", "refresh", "quit", "cd")` (`cli_parse.py:502`), checked on `argv[0]`. `stack` moves to `u-env`, so that check reads the command word, wherever it is.
- **Help:** `cli.cmd_help` (`cli.py:152`) looks a topic up in the top level's choices. `_described` (`cli_parse.py:505`) fills each description from its help.
- **Completion:** `complete._commands` (`complete.py:119`) reads one level of subparsers. `env/complete.bash` answers `cd`, `refresh` and `quit` itself, and those three stay at the top level.
- **Generated docs:** `docs.commands_page` and the MAP's command list (`docs.py:206`, `:237`) walk the top level's subparsers.
- **Where the old names are written:** `heimdall <moved command>` is written 328 times in `framework/`, 111 in `tests/`, 166 in `docs/stable/`, 49 in `docs/reference/` (generated), 5 in `env/` and 1 in `gjallarhorn.sh` (counted with grep, 2026-12-01).
- **Stored command lines** (a run's `argv`, `runs.py:132`, replayed by `--again` and relaunches, `runs.py:730`) are `heimdall run …`. `run` does not move.

## Design

1. **One table of groups.** In `cli_parse`: `GROUPS = {"utils": (...), "u-res": (...), "u-rec": (...), "u-lib": (...), "u-env": (...)}`. Each command's parser is built once, by the code that builds it today. Building it moves into a function per command (or one function per command family), so the same code can be called under a group and once more for the hidden alias.
2. **The parse.** If `argv[0]` is a group, then `argv[1]` names the command, and it must be one of that group's. A bare group prints its commands, with each one's help. The rest is today's path. `args.group` records the group (for hints), and `args.command` stays the command's own name.
3. **Hidden aliases.** Each moved command is also added at the top level with `help=argparse.SUPPRESS`, so neither the help nor completion lists it. Using one runs the command, and prints `now heimdall u-res stats` on stderr. `watch` and `stop` say `now heimdall runs -w` and `-s`.
4. **The help page.** The top level's help lists the top-level commands, then each group with its commands, one section a group. `heimdall help X` takes a command's own name or `GROUP X`.
5. **Completion.** `complete` descends one more level when the first word is a group.
6. **Hints and text.** One function, `cli_parse.spelled(name) -> "heimdall u-res stats"`, gives each command's full spelling. The hard-coded `heimdall <moved>` strings in `framework/` are rewritten mechanically, and each module keeps its own phrasing. The tests' expected strings change in the same commit as the code that prints them.
7. **`u-lib`** (gate 2 Q1). The library's `action` positional becomes four commands. `cmd_library` takes `args.command` in place of `args.action`. The library's waiting while a job runs is unchanged.
8. **Docs.** `commands_page` and the MAP walk the groups. Each command's heading carries its full spelling. Stable docs are respelled only on the order of gate 2 Q4.

## Not yet specified

- Is a command's `--help` heading written `heimdall u-res stats`? Recommended: yes (`prog` set to the full spelling).

## Phases (for the round)

1. The groups table, the parse, a bare group's listing, and the hidden aliases. The handlers are untouched.
2. Help, `help X` and completion.
3. `u-lib`'s four commands.
4. Hints respelled with `spelled`; the tests' strings; the generated docs regenerated.
5. Stable docs respelled (if ordered).

## Checks

- Every command's own name is unique across all the groups: a test walks `GROUPS` and the top level.
- For every moved command, `parse([group, name, ...])` and `parse([name, ...])` give the same `Namespace`, apart from `group`. The alias prints its one `now …` line.
- `heimdall u<TAB>` gives the five groups; `heimdall u-res <TAB>` gives its four commands.
- `heimdall --plain` help lists no hidden alias.
- After phase 4, `grep -rn "heimdall \(stats\|rank\|…\)\b" framework tests env` finds only the aliases' own table.
