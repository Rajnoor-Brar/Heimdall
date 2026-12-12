# P0 · HEAD loads again; the PDF sets; LHAPDF's data path

Blocked by: — · Size: S

## P0.1 · `standard.toml` loads (XS)

- Acceptance: `[packages.onnxruntime]` has one `release`; a new test loads every `*.toml` under `recipes/` with
  `tomllib` and fails naming the file and line.
- Files: `recipes/toolkits/standard.toml:434-435`; new `tests/runner/test_recipes_load.py`.
- Seam: the files on disk.
- Check: `python -m pytest -q tests/runner/test_recipes_load.py tests/runner/test_stack_build.py -m 'not slow'`
- Log: 2026-12-12 done, `37efd2fa` (with `py.py` out: Implementation_Notes). The load test failed on the old file; 106 passed after.

## P0.2 · `pdf_sets` keeps what the recipes and fixtures need (XS)

- Acceptance: `settings.toml`'s `pdf_sets` is the developer's 29 sets plus every set named by a recipe's check or
  configure note (`standard.toml`), `tests/fixtures/`, and `framework/schema/run.toml`'s examples; the comment above it
  says so. A test asserts each such name is in `pdf_sets`.
- Files: `recipes/settings.toml:49`; `tests/runner/test_recipes_load.py`.
- How the names are found: `grep -rhoE '"[A-Za-z0-9_]+(lo|nlo|nnlo|LO|NLO|NNLO)[A-Za-z0-9_]*"|CT10|cteq6l1|CT14lo'` over
  `recipes/toolkits/standard.toml tests/fixtures framework/schema/run.toml`, then read each hit (a PDF set, or not).
- Seam: the settings file and the fixtures.
- Check: `python -m pytest -q tests/runner/test_recipes_load.py`
- Note: the `pdfsets` digest moves (its sets are in it, `build_stack.py:775`): on the lab PC it shows `changed`, and
  `lhapdf install` of the added sets is all a rebuild does. Say so in `Implementation_Notes.md`.
- Log: 2026-12-12 done, `9b31bc98`. The test failed on the old list. `test_docs`: one failure from before the round (rt2yd, Implementation_Issues).

## P0.3 · A recipe's `exports`; `LHAPDF_DATA_PATH` follows LHAPDF's recipe (S)

- Acceptance:
  - A recipe key `exports = { VAR = "<path with placeholders>" }` (in `FIELDS`, not in the digest).
  - After a package installs, its exports are written, expanded, to `stack/.stamps/exports` (one `VAR=value` a line;
    a package's line replaced on its rebuild, others kept).
  - `env/heimdall_env.sh` reads that file after its own defaults: a line there overrides `LHAPDF_DATA_PATH`'s
    `share/LHAPDF` (`:271`); no file or no line leaves today's value. The image's `:276` append stays after it.
  - LHAPDF's recipe: `exports = { LHAPDF_DATA_PATH = "{install}/pdfs:{install}/data/LHAPDF" }`.
  - The `pdfsets` package runs `lhapdf install` with `LHAPDF_DATA_PATH` set from LHAPDF's exports (its `env`), so sets
    land in `{install}/pdfs`.
- Files: `recipes/build_stack.py` (FIELDS, the stamp step near `:1798`), `recipes/toolkits/standard.toml` (lhapdf,
  pdfsets), `env/heimdall_env.sh:265-276`, `tests/runner/test_stack_build.py`, a shell test beside the existing
  `heimdall_env.sh` tests (`grep -ln heimdall_env tests/runner/*.py`).
- Seam: a scratch stack with a stamp folder; `bash -c 'HEIMDALL_INSTALL=… source env/heimdall_env.sh; echo $LHAPDF_DATA_PATH'`.
- Check: `python -m pytest -q tests/runner/test_stack_build.py -k "exports or pdfsets" ; python -m pytest -q tests/runner -k heimdall_env`
- Never: write `~/Himinbjorg/stack/.stamps/exports`. The lab PC has none until its LHAPDF is rebuilt (gate 8).
- Log: 2026-12-12 done, `05bf8656`. The folder is `{install}/data/LHAPDF` (Implementation_Notes: `--with-pdfsets-path` is no option). 154 passed (stack, load, complete).

## P0.4 · The live doc (XS)

- Acceptance: `docs/live/recipes.md` (format: work.md § Live docs; `affects: stack, base, build-fixes, platforms`;
  `issue: I-80, I-60, I-61`), holding P0's facts: `exports`, `pdf_sets`' rule, LHAPDF's data folders.
- Check: `python -m pytest -q tests/runner/test_docs.py`
- Log: 2026-12-12 done with P0.2 and P0.3.
