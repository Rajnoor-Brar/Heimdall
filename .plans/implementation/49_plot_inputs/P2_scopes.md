# P2 · pre and post in the chain

## P2.1 · the forms

- `config._retired`: `[errand]`/`[cfgs.<name>]` `pre` → `before`, `post` → `after`, said once (`say_retired`); both on one table refused.
- `config._configuration`: a chain whose first entry is `{ before = [...] }` and/or last is `{ after = [...] }` gives the configuration's pre/post groups, over `before`/`after` inherited; a table that sets `before` and whose own chain has a `before` entry is refused. Any other table in a chain is refused (`config_chain._groups`).
- Schema: `before`/`after` on `[errand]` and `[cfgs.<name>]`; `pre`/`post` gone from the schema (read by `_retired` only); chain's doc names the entries.
- `session_plan`'s "no post tools" / "no pre tools" errors cite `after`/`before`.
- Check: `python -m pytest -q tests/runner/test_chain_scopes.py tests/runner/test_runs.py tests/runner/test_cluster.py tests/runner/test_pause.py tests/runner/test_identity.py tests/runner/test_errand_file.py`.

## P2.2 · fixtures, tests and docs in the new form

- `Demo/jets.toml`, `Demo/inproc_jets.toml`: `post` → the chain's `{ after = [...] }` entry; the tests that write `pre`/`post` write `before`/`after` (one keeps the old form, for the retirement's test).
- Identities of the post fixtures unchanged (the golden file).
- Check: as P2.1, with `tests/integration` tests naming those fixtures (`-k jets`), fast ones.

## P2.3 · the rewrite script

- `forge/rewrites/`-style script under the round's scratch (outside the package): `pre`/`post` in errand files → `before`/`after`; dry run by default; refuses a live run's work dir, an unparsable file; backs up what it writes. Not run on any work dir (on order only).
- Check: its dry run on a scratch copy of the fixture work dir lists the two fixture edits.
