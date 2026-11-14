# Phase 2 · The default flipped

### Step 2.1 · `default = true`; fixtures pinned where they assert folders (S–M)
- **Acceptance:** `[errand.library] default = true`, its note rewritten (pooled by default; an existing Run's own folders stay its own); a new errand of the fixture pools with no `library` key; R4 for each test that asserts a folder's shape, each named in the commit; the reference regenerated.
- **Files:** `framework/schema/run.toml` (`:167-172`), `docs/reference/`, `tests/fixtures/work/configs/**` or the tests' scratch templates (named), `docs/live/library-default.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 1.1.

## Log
