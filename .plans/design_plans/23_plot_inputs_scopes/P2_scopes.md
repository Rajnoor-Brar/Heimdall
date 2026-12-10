# P2 · Scopes: pre and post written in the chain

## The work

- **`config_chain`** reads a chain entry `{ before = [...] }` and `{ after = [...] }`, each a list in the chain's group form, into `configuration.pre` and `configuration.post`. The rest of the chain is `configuration.chain`, as today.
- **Refusals:**
  - `before` anywhere but first, or `after` anywhere but last;
  - two of either;
  - a table with other keys or both keys;
  - an empty list;
  - `pre` with `before`, or `post` with `after`, in one configuration.

  Each names the configuration and says where the entry goes.
- **`[errand] before` and `after`:** the errand-wide form, inherited like `pre`/`post` today. A configuration's own `before`/`after` entry replaces it, as a configuration's `pre` does now.
- **The old keys:** `pre` and `post`, on `[errand]` and `[cfgs.<name>]`, read as `before`/`after` until 2027-01-01, said once a process by `errors.say_retired` (`config._retired`).
- **Nothing else moves:**
  - the stages keep their names (`pre`, `post`), folders (`<cfg>/pre/`, `<cfg>/post/`), bus events and cluster jobs;
  - `config._check_used` reads `@q` in them as now.
- **The schema:** `[errand.before]`, `[errand.after]` and the chain's notes; `pre`/`post` marked retired; references regenerated.
- **The rewrite script** for the developer's work dirs (work.md § Rewriting a work dir): `pre`/`post` into the chain's ends, or `before`/`after` on `[errand]`. Written and dry-run in this phase; run only on the developer's order.

## Checks

- Tests:
  - the pre and post fixtures plan the same identities in both spellings (`tests/golden/identity_parts.json` unchanged);
  - each refusal;
  - the old keys said once;
  - `--plan` and `--show-config` show the stages as before;
  - the cluster's pre and finish jobs unchanged.
- The rewrite script's dry run on a scratch copy of the fixture work dir.

Live doc: `docs/live/chain-scopes.md` (`affects: chains, scale, stages, errand-file, programs, cluster`).

Blocked by: P0.
