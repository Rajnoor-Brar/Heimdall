---
id: live-overhaul-decisions-65
summary: the command and cutover decisions made in round 65
affects: runner, verify
---

# Round 65 decisions

**Now holds:** [overhaul-cli](overhaul-cli.md) describes the switched CLI; its inventory owns every carried, renamed and refused flag.

**Decisions:**
- V696 · One inventory accounts for the old commands and flags. Queue and registry operations wait for G25; worker-only launch flags are refused. `runs --cancel` cancels a task; `--jobs` limits Slurm foremen.
- V697 · Launch flags `--keep`, `--restat` and `--redraw` wait until round 66. Late drawing commands retain their flags. `intensity` and `packaging` replace the old logging preferences.
- V698 · A launch carries its mark, show-config, cards, overwrite, serial and definitions. A record launch reads its snapshot and the errand's CLI preferences.
- V699 · One parser tree supplies help, completion, preferences and refusal. Docs and completion live beside the CLI; knowledge and explain live in utilities. Run controls accept one ask at a time.
- V700 · A launch chooses an explicit scheduler first, then the work or machine preference, then Slurm on a login node, otherwise direct. The inferred choice is said with its override.
- V701 · A direct launch names other direct Runs live on this host and records a Warning: their workers share the machine's cores.
- V702 · `work.mk` delegates to make/work.mk. The CLI uses venv3 or explicit PY3, and refuses a missing interpreter with the bootstrap hint. The converter remains unchanged.
- V703 · A launch runs one configuration. A sweep in turn waits for G25's queue and is refused with the single-configuration alternative.
- V704 · A launch pools points into the library, preserving existing-only behavior, recording use, checking disk space and removing dropped points before writing its snapshot.
- V705 · A document task writes the plot document and says how to draw it when the Run ends without drawing.
- V706 · `--intensity` accepts each level's name or number.
- V707 · The point record estimate is measured again for the new layout. Its code owns the estimate; stable cost prose waits for its live overlay and later crystallisation.
- V708 · An errand's `parallelism` is refused, naming `[local] workers` (a Slurm job's cores: `[slurm] sizes`); it is not read as the new key.

**Stable pages need:** the later documentation pass incorporates these decisions into their owning pages.
