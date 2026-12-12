# P4 · `base = "system"` retired (I-80)

Blocked by: P2 · Size: M (runs before P3)

## P4.1 · The engine (M)

- Acceptance:
  - `BASES = ("conda",)`; `base = "system"` anywhere (settings, machine.toml, command line) is refused: "base = system
    is retired (I-80): Heimdall builds on its conda base; `python3 recipes/build_stack.py --base` makes it". A
    Himinbjorg with `venv/` and no `base/` (`options()` `:437`) gets the same refusal, never a silent switch.
  - Gone: `apt_packages` (settings.toml), a recipe's `apt` key, `system()` (`build_stack.py:1271`), the venv's making
    (`[packages.python]`'s `venv` `pre`, now base.toml's `pth.py` form only), the Homebrew paths (`:1488`, `HOMEBREW_*`),
    the `--rebuild-broken` hints that name apt.
  - `[packages.python]` is the base's (base.toml's form becomes the recipe).
- Files: `recipes/build_stack.py`, `recipes/settings.toml`, `recipes/toolkits/standard.toml` (`apt` keys; P3 then splits it), `recipes/base.toml`,
  `tests/runner/test_stack_build.py` (`test_the_old_way_is_apt_and_a_venv`,
  `test_a_himinbjorg_made_before_the_base_stays_on_the_system`, `test_the_system_packages_carry_what_decks_need`,
  `test_new_recipes_say_so_and_bring_their_system_packages`: rewritten to the refusal or deleted with the feature).
- Check: `python -m pytest -q tests/runner/test_stack_build.py tests/runner/test_recipes.py -m 'not slow'`
- Log: 2026-12-12 done. `BASES = ("conda",)`; `RETIRED` said for `base=system` and for a root with `venv/` and no `base/`.
  Gone: `system()`, `apt_packages`, `system`, `python` (settings), the `apt` key and its four uses, `context()`'s venv
  branch, `KEEP_PREFIXES`' `HOMEBREW_`, the conda-forge-needs-conda check, `--base`'s system refusal. `[packages.python]`
  is base.toml's form (its digest unchanged: the same probe and pre). The four named tests became the refusal
  (`test_the_system_base_is_retired`), the base's decks group, and the base's packages; 18 more dropped their
  `base=system`/`system=false` words, four assertions followed (a pixi fetch in a dry run, the base's rivet args first,
  a base not made has no hash). `--compare` as P2's; the dry runs equal P1's but for `-jN` (the machine's load).

## P4.2 · The framework (S)

- Acceptance: `bifrost` (`-python` into a venv on a system Himinbjorg, `bifrost.py:13`, its `pip()`), `doctor.py`,
  `site.py`, `gjallarhorn.sh`, `env/heimdall_env.sh` (venv branches): the system-base branches removed; a venv-only
  Himinbjorg gets the engine's refusal message.
- Files: as named; `grep -rn 'venv\|"system"\|apt' framework/runner/{bifrost,doctor,site}.py gjallarhorn.sh env/heimdall_env.sh`
  lists the sites first, into this step's log.
- Check: `python -m pytest -q tests/runner/test_bifrost.py tests/runner/test_doctor.py tests/runner/test_site.py -m 'not slow'`
  (each that exists; `ls tests/runner/test_{bifrost,doctor,site}*.py`)
- Log: 2026-12-12 done. Sites: `gjallarhorn.sh:36,64-66`, `env/heimdall_env.sh:7,22,214,235-240`, `framework/bin/heimdall:13`,
  `site.py:98-100`, `doctor.py:53,84`, `bifrost.py:13,161-206,283,420`, `cli.py:254`. gjallarhorn.sh refuses a root with
  no `base/activate.sh` (the retired message for a `venv/`, else "no base"), with `build_stack.py --base`;
  `HEIMDALL_VENV` stays, the base's env (the tools read it). bifrost turns build_stack.py's refusal into its own error.
  Tests: test_bifrost (the refusal), test_roots (the image modelled with a base and its own LHAPDF), test_setup and
  `support.python_env` (no venv branch), conftest's links.

## P4.3 · The Mac's Homebrew path (XS)

- Acceptance: `recipes/platforms/mac/system.toml` and `Brewfile` deleted; `platforms/mac/README.md` deleted (its
  pointer goes into `platforms.md`).
- Check: `git grep -n 'Brewfile\|system\.toml' -- ':!.plans'` prints nothing but `docs/` lines P6 rewrites.
- Log: 2026-12-12 done. `system.toml`, `Brewfile`, `README.md` deleted; build.sh is the conda path only. `git grep` leaves
  `docs/stable/setup/platforms.md` (P6) and `launch.sh`'s Homebrew bash, kept: a Mac's bash 3.2 before its base exists.
