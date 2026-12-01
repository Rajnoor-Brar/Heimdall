# P1 The groups

Design: [design 18 P1](../../design_plans/18_command_groups/P1_groups.md).

**P1.1 `groups.py`** (rank 0): `GROUPS = {"utils": (...), "u-res": (...), "u-rec": (...), "u-lib": (...), "u-env": (...)}`, `GROUP_OF` (command → group), `ALIASES` (`watch` → `runs -w`, `stop` → `runs -s`, `library ACTION` → `u-lib ACTION`), `spelled(name)` (the full spelling), and `canonical(argv)` (an argv in the group form).

**P1.2 The parse** (`cli_parse.parse`). A group word reads the next word as one of its commands; a bare group prints its commands. A moved command's bare name still parses, and prints `now heimdall …` on a terminal (assumption 1). `args.group` records the group. `args.argv` is canonical. A moved command's parser gets `prog` set to its full spelling, and it is taken out of the top level's listing.
- Check: `tests/runner/test_groups.py`.

**P1.3 Help and `help X`.** The top level's help lists the top-level commands, then a section a group. `heimdall help X` takes a command's name, `GROUP X`, or a group.

**P1.4 Completion** (`complete.complete`): a group's commands after its word; that command's arguments after that.

**P1.5 `u-lib`'s commands:** `list`, `verify`, `prune` and `adopt`, each its own parser, with the options it takes. `cmd_library` reads the command's name.

**P1.6 Docs:** `commands_page`, the MAP's and context's command lists walk the groups, each command headed with its full spelling.

**P1.7 Hints respelled** in `framework/`, `env/`, `gjallarhorn.sh`, the tests' expected strings, `docs/live/` and `docs/stable/` (Q4: mechanical only), by one script whose pattern list comes from `GROUPS`. `runs.again` takes the group form, and reads a bare moved name as its group's (assumption 2).
- Check: `grep` for `heimdall <moved>\b` outside `groups.py` and the alias tests finds nothing.
