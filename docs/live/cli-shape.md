---
id: live-cli-shape
summary: The command line has one spelling for each thing it does: -D overrides, --sets picks sets, --plan looks, --yes confirms.
affects: everyday, tools-overview, glossary
---

# The command line's shape (live)

## Now holds

- `-D KEY=VALUE` (or `--define KEY=VALUE`) overrides one value for this command, in the file's own names (`-D errand.events=100`), repeatable. It is on `run`, `status`, `clean`, `check` and `cluster`, declared once (`cli.add_overrides`), and read as `args.overrides`. A Run's snapshot keeps the overrides it ran with, and `reproduce`, a queued run and a cluster job are handed them as `-D`.
- `heimdall rank AE|AER --sets NAMES` ranks those sets (comma-separated), as `plot` and `stats` take it; left out, every set found. `rank` takes no abbreviation of an option, so `--set` is unknown there too.
- `--keep WHAT` is one flag, declared once (`cli.add_keep`), on `run`, `cluster`, `plot` and `stats`; each takes its own words (`cli.KEEPS`): `logs`, `journal`, `work`, `cache` on run and cluster, `cache` and `style` on plot, `cache` on stats. A word another command takes is refused: `--keep style is plot's`. `--logs` and `--journal` stay as run's shorthands.
- `--plain` is the top parser's alone, and parses anywhere on any command: plain lines, no live view, no colour, no links.

## No longer holds

- `--set KEY=VALUE` on any command: an unknown option. `rank --set SET`: an unknown option.

## Decisions

- **V414** `plot --keep style` is checked against plot's own words in `main`, never handed to a run's keep words, which refused it.

- **V413** `-D` is the override's one spelling, declared once with one help: `--set` meant both an override and, on `rank`, a set, and was declared seven times.

## Stable pages need

- Done with the step: the guide, setup, start and internals pages name `-D` and `rank --sets`.
