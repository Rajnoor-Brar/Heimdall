# Round 68 · The app (design 34)

Stage 3. Built on the developer's order of 2026-12-22: "seems right, make it, refinement will come as i see it myself in terminal". Source: [design 34](../../design_plans/34_app/00_Plan.md), its [pages](../../design_plans/34_app/01_Pages.md) and its [ledger](../../design_plans/34_app/02_Ledger.md), which this round answers line by line.

## The gate

U1–U6: each (a), the recommendation. The stops ⏸ U1 and ⏸ U2 fall away on the developer's word: the round is built through, and the developer refines it in the terminal afterwards. It runs before round 67's P1b, also on that word; it touches no work dir and no cluster.

## How it is done

- On branch `app`, in a checkout of its own in the forge's scratch, merged into `main` when it passes.
- `core.ui` stands below `core.cli`, so the parser and the completers are given to the app by `core/cli/app.py`, never imported.
- A test before each behaviour; pages are driven and their command read, pictures only beside that.
- Never: a work dir written but by a command or an ask, `tests/reference/`, an identity, an app rebuilt.

## The map

| Step | Builds | Verified when |
|---|---|---|
| A | `commands.py` (each command from the parser, its line read and written), `[ui]`, `chips`, `rows`, `tree` | `tests/core/ui/test_commands.py`, `test_rows.py`, `test_ui_settings.py` |
| B | the frame, the Run page | an errand of the fixture work planned from the page, by keys and by mouse; every size |
| C | Runs | each action's line, by state; a Run of another work dir acted on there |
| D | Watch | the recorded cases; 256 workers within 100 ms a refresh |
| E | the six command pages, pickers, output, `ctrl+p` | every command on one page or named as left out; what deletes says so first |
| F | a real Run launched, watched, stopped and ranked from the app; the ledger's Built column; the live doc; the suites | all pass |

## Decisions made while building

See [Implementation_Notes.md](Implementation_Notes.md).

## Progress

- 2026-12-22: ordered and begun; A–E built, driven at 80×24, 110×30 and 150×46 in both themes; F: real Runs launched, watched, stopped and ranked from the app in scratch. 256 workers: 34 ms a refresh at worst.
- 2026-12-22: on `main` and pushed (`b79726cb`). Run before: the UI's, watcher's, foreman's, docs' and rank tests, and `tests/painter/test_views.py`; the full suite was stopped on the developer's word and is still to run on this code.
