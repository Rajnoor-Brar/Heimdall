# Round 37: implementation notes

Each decision made off the plan, with its date, step, why and where.

| Date | Step | Decision | Why | Where |
|---|---|---|---|---|
| 2026-12-01 | P1.1 | `groups.py` is rank 5, in `cli_parse`'s family row, not rank 0 (assumption 3 changed) | doc:runner's rank table needs a row a module and the page sat at its 12 000-byte cap; a family row costs a word. Only rank-5 modules read it; `runs.again` reads the one moved drawing itself | `RANKS`, runner.md, `runs.again` |
| 2026-12-01 | P1.2 | Every command keeps its parser in the one subparsers action; a group's word is a parser too, with no arguments, so the listing and TAB show it | `parse` reads past the group's word (`groups.ungrouped`); argparse's own nesting would break the intermixed parse | `groups.grouped`, `groups.ungrouped` |
| 2026-12-01 | P1.2 | `heimdall list`, `heimdall archive` (never top-level) are refused with the new spelling, not aliased | an alias is for a name that existed | `groups.NEW` |
| 2026-12-01 | P1.2 | The grouping helpers live in `groups.py`, not `cli_parse` | `cli_parse.py` went over 800 lines | `groups.py` |
| 2026-12-01 | P1.3 | `heimdall help`'s topic takes up to two words | `heimdall help u-res stats` (design 18 P1 §4) | `cli.cmd_help`, `cli_parse` |
| 2026-12-01 | P1.6 | The commands page keeps each command's short help, now read from `commands.helps` (hidden ones' too) | the hidden aliases leave `_choices_actions`, which held the helps | `groups.grouped`, `docs.commands_page`, `docs.context_page` |
| 2026-12-01 | P1.7 | The respelling also takes `heimdall library` alone to `heimdall u-lib`, `heimdall watch` to `heimdall runs -w`, `heimdall stop` to `heimdall runs -s`; three sentences it made circular were rewritten by hand; anchors to respelled headings follow (`#heimdall-u-res-rank`) | mechanical, as Q4; a sentence saying "X is X" says nothing | runs-controls.md, watching.md, runs-listing.md, plots-statistics.md |
| 2026-12-01 | P1.7 | `test_groups` scans framework, env, gjallarhorn.sh and the docs for an old spelling; a line naming one as such (`once \`heimdall …\``, or 2027-01-01) passes | the plan's grep, kept | `tests/runner/test_groups.py` |
| 2026-12-01 | P1.7 | `test_image`'s launch line keeps `heimdall where`: it is the user's command passed into the image as typed | an image built before this round holds a Heimdall without groups | `tests/runner/test_image.py` |
| 2026-12-01 | P1.6 | `keys.md` and `settings/style.md` regenerated with only this round's line (`heimdall utils explain`); their grid and gap defaults left as committed | those follow the developer's uncommitted style edit, not this round | `docs/reference/` |
| 2026-12-01 | P2.1 | `archive.roots(work)` reads the `HEIMDALL_*` variables only for this shell's work dir; another (`--into`) is its own folders | the variables name this work dir's roots; tests set them to scratch | `archive.roots`, `archive.cache_of` |
| 2026-12-01 | P2.1 | A second archive in the same minute is `<A>-<stamp>-2.tar.gz`, never a replacement | `plan` names by the minute | `archive.plan` |
| 2026-12-01 | P2.2 | The commands ask for their word only on a terminal; off one without `--yes` they are refused (`not done`, hint `--yes` or `--plan`) | a script never waits on a prompt | `cli_house._ask` |
