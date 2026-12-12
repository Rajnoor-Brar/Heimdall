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
- Log:

## P4.2 · The framework (S)

- Acceptance: `bifrost` (`-python` into a venv on a system Himinbjorg, `bifrost.py:13`, its `pip()`), `doctor.py`,
  `site.py`, `gjallarhorn.sh`, `env/heimdall_env.sh` (venv branches): the system-base branches removed; a venv-only
  Himinbjorg gets the engine's refusal message.
- Files: as named; `grep -rn 'venv\|"system"\|apt' framework/runner/{bifrost,doctor,site}.py gjallarhorn.sh env/heimdall_env.sh`
  lists the sites first, into this step's log.
- Check: `python -m pytest -q tests/runner/test_bifrost.py tests/runner/test_doctor.py tests/runner/test_site.py -m 'not slow'`
  (each that exists; `ls tests/runner/test_{bifrost,doctor,site}*.py`)
- Log:

## P4.3 · The Mac's Homebrew path (XS)

- Acceptance: `recipes/platforms/mac/system.toml` and `Brewfile` deleted; `platforms/mac/README.md` deleted (its
  pointer goes into `platforms.md`).
- Check: `git grep -n 'Brewfile\|system\.toml' -- ':!.plans'` prints nothing but `docs/` lines P6 rewrites.
- Log:
