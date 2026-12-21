---
id: caches
summary: the prepare cache: what it keeps, its key, what counts as a hit; the card checks' answers
code: framework/core/tools/tools.py, framework/core/execution/point.py, framework/core/execution/sizing.py, framework/core/tools/tools_check.py
---

# The prepare cache

A tool folder may declare a **prepare step**: slow work that depends on the card but not the seed or event count, such as Sherpa's and Whizard's integrations, `Herwig read` or MadGraph's process directory.

- **Where:** before the point's groups, as its own supervised step (at least an hour before it counts as stalled), in `.cache/<A>/<tool>/<key>/`.
- **The key** (`tools_argv._prepare_key`): the tool, its binary's sha256 and its final config before seeds, without the lines setting the folder's `ignore` keys (the event count). With `key = "base"`, its base cards alone, cleaned of comments (MadGraph builds from the proc card). So every point, replica, rerun and event count with the same physics shares one entry, and a comment in a base card rebuilds nothing (V273).
- **A hit:** the entry holds a `.prepared` stamp, written only after the step exited 0 and left its `marker` file. An interrupted integration is redone, never used.
- **The stamp** holds what ran, when, its `seconds`, `card_sha256`, and the `record` and `point` that filled it; the step's digest is copied in as `prepare.log`, and a hit names it. Its name stays `.prepared`: renaming it would integrate every Sherpa point again.
- **In use:** `{prepared}` names the entry in argv and cards; `--plan` shows each step and whether it is cached. A product asked for in `generate_cards` (`"herwig:run"`) runs the step on demand.
- **Shared safely:** a point waiting on an entry another fills polls both locks each second, so a stop ends its wait and leaves the entry untouched: see [run-flow](run-flow.md).

## The card checks

`tools_check.check_cards` keeps each answer by the card's text (the final config before seeds) for the process, and in `.cache/<A>/checks/` when the run keeps `cache`; a file there is read either way. So a Slurm job rechecks its own cards unless the submission kept `cache`. Each process writes its card under its own name, as jobs may check at once.
