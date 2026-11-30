# P2 · An assignment need not match its config folder (suggestion 6)

## Wanted

A config under `configs/<folder>/` may name another `[errand].assignment`.

## Context

- **The one refusal** is `config._errand_table`, `config.py:216`: "[errand].assignment is 'X' but the file is in configs/Y/ … they must match".
- **Bare paths already resolve from the file's folder.** `config_imports._assignment_of` (`:258`) and the `BESIDE` keys (`paths.py:597`) pass `folder=`. The `ROOTS` fallback `configs_root() / assignment` (`paths.py:602`) is used only when no folder is given. The phase checks every caller.
- **The assignment chooses** `records/<A>/`, `results/<A>/`, `build/<A>/` (`ROOTS["executable"]`) and the library (`records/<A>/library/`). The config's folder chooses only where the file is found: `heimdall run <folder>/<file>` and imports named `<folder>/<file>`. `<E>` is already apart from the file's name ([errand].name).
- **`heimdall ls <A>`** globs `configs/<A>/*.toml` (`house.config_names`, `house.py:56`).
- **Work dir 1:** 12 files in `eic2/`, `h1/` and `legacy/` name `eic`, `PhotoProduction` or `legacy`, and are refused today (I-181).

## Decision (Q10)

- `assignment` becomes optional. It defaults to the config's folder under `configs/`, and is required for a file outside it.
- Any other name is allowed.
- `heimdall ls <X>` keeps naming the folder, and shows the assignment beside each row when it differs.
- The docs' `<A>/<E>` for a config's name becomes `<folder>/<file>`. For records it stays `<A>/<E>/<R>`.

**Against:** two folders may then feed one assignment's records. The existing clash check (`config._shared_folders`, two configurations writing one Run folder) still refuses a real clash. The phase tests it across two folders.

## Check

`tests/runner/test_config*.py`. A new test: a file in `configs/x/` with `assignment = "y"` plans into `records/y/`, and its bare `card` resolves beside it.
