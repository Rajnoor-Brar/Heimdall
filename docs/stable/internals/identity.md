---
id: identity
summary: what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity
code: framework/core/tools/identity.py, framework/core/tools/record.py, framework/core/tools/tools.py, framework/standard/tools/pythia/tool.toml
---

# Identity and seeds

## Identity

A point's identity is a sha256 (`identity.identity`) over what decides its result (`identity.identity_parts`):

| Part | Holds |
|---|---|
| `threads`, `events`, `groups`, `prelim` | the point's size and the shape of its chain |
| `tools` | for each rendered tool, below |
| `seeds` | the seed rule: `"generator"`, `["manual", seed]` or `"random"` (`identity.seed_rule`) |
| `upstream` | post stages: the identities of what they read |
| `products` | what a context file was asked to give |

Each rendered tool gives its tag, tool, `exe` and its sha256, `flags`, `options`, `config_values`, `card`, `argv`, plus `prepare`, `config`, `replica` and `files_sha256` when it has them.

- `card` is the tool's **final config** before its seed lines: the file the tool reads, made by `core/tools/cards.py` from its base cards, the point's settings, quantities, built-ins and footer, with no comments, each value in one spelling (`cards.canonical`), written in the folder's `[card] order` ([tool contract](tool-contract.md)). Its inert settings (a tool folder's `[card] inert`) are written to the card and left out of the identity's (`cards.identity_lines`), so a display setting moves no identity and no seed. So a comment, a blank line, a re-spaced line, two commuting lines swapped or a sweep reordered make no new point, a value equal to the base's writes the same card, and no file's raw bytes or path is hashed (V271).
- `argv` is written with the point's folders as `{out}` and `{res}`, and all paths are made portable at the end of planning (`tools._portable_parts`), so moving Himinbjorg or a work dir reruns nothing (V137). A prepare step's `.cache/` folder is `{prepared}` in its own step's parts and `{prepared:<tag>}` in another's (Herwig's `point.run` as `{prepared:herwig}/point.run`); the folder's hash stays in the step's `prepare` part, so another checkout or cache root keeps every identity, and two clones' library entries pool.
- The identity is computed before seeds are written into the cards, so there is no circularity.
- **A merged point's** identity (a point of shards: [run-flow](run-flow.md#combine)) is its shards' identities in order, its merges' and once-groups' parts, and the tree. With spares it holds every shard's identity and `spares: K` (none when K = 0); which N merged is recorded (`merge.json`'s `quorum`, `used`), never hashed. A shard's is what a point with its values and events has; a plain split's shard k ≥ 2 adds k to its generators' `replica` part, so shard 1 is the point unsharded. Each shard is seeded and keyed in the library as a point. A tool's `copies` are in its argv: their folder is `shards/`, so renaming it would rerun every point with copies.

**In no identity:** a point's name, `serial` and every folder name (V12), `[local]` and `[slurm]` (V36), and every plot setting, figure, style and `base.toml`. Those redraw, with `--stages plot` or `heimdall plot`.

The parts are saved as `identity.json` beside `.complete`, and `heimdall run … --why` diffs them against today's plan (V57). Records of these identities are format 2 (`record.FORMAT`); an older Heimdall refuses them rather than read every point as stale, and records made before are remade once, never read in two forms (V272).

**A Run's baseline is no identity.** `serials.baseline` (what every point of a configuration is given before its own values) chooses the Run a run goes into ([run flow](run-flow.md)); `identity_parts` does not hold it, and nothing reruns for it. What each point was given is in the Run's `config/<point>/point.toml`.

## Skipping

A point is complete when its `.complete` holds its identity (`record.is_complete`), and then it is skipped. `.complete` is written last, after the count checks, so a half-written point is never skipped. `record.stale` adds `--rerun`, and a resumed `--rerun` job's cut-off time, so what the paused job ran itself is not run again.

Identity is per point: every point runs its whole chain, and nothing is shared between points (V9), unless the errand asks for [the points library](#the-points-library). A sweep of a Rivet option regenerates the events each time; to avoid that, keep the events as a `[prelim]` file in one configuration and analyse them in another.

## The points library

`[errand] library = true` (the default, `"fill_only"` or `"existing_only"`) pools generation points per Assignment, so two Errands that ask for the same physics run it once. The key (`library.key`, `library.parts`) is the identity: no part names a point, so its parts are the key's, the seed rule with them (a manual seed is in the key, a random or generator seed is not).

The setting is in no identity or seed, so nothing reruns when it turns on. A point whose folder in its Run is the Run's own (holding anything, not a link) is planned with no key and stays the Run's own (`library.own_folder`) until `heimdall u-lib adopt`.

Under `"existing_only"` a point is present when it is complete for its plan or its entry's `.complete` holds its key (`library.present`); one that is not is planned `absent` (`library.ABSENT`) and never run. A point whose records folder is a link into the library is a library point whatever its config says (`library.linked`, V263), judged by the entry its link names (V267).

An entry is `records/<A>/library/<key16>/` (`.complete` holding the key, `identity.json`, `provenance.json`, `attempts.jsonl`, the lock) and `results/<A>/library/<key16>/`.

A Run that uses it has relative links `points/<name>` → `../../../library/<key16>` in both trees, so every reader of those paths works as before, and a point complete in its entry is skipped for every Run whose key it is: `record.recorded_identity` returns the plan's own identity when the marker is the plan's key.

A library point's seed is the entry's recorded one, whatever this plan's seed rule would draw: `seed = "random"` draws once a setup, and fresh events take `--rerun` or `library = false`. A shard's entry is linked as `points/<point>/shards/<tag>`, which `prune` keeps and `verify` checks. The entry's lock (`record.lock_file`) lets one session run it whichever Run asks.

A stage (pre, post, an older Run's combined group) and a merged point's merges are never pooled. `library.py` is the module; `record` never imports it. The command and the setting are in [outputs](../guide/outputs.md) and [scale](../guide/scale.md).

## Seeds

Seeds follow the generator, not the point (V22). The **seed basis** (`identity.seed_basis`) hashes the tools with `produces_events`, without their `argv`, plus threads and events. A detector simulation or analysis downstream does not move it, so one generator set-up gives the same events in any configuration, and a chain's point and an integrated program's compare bin for bin. `tests/core/errand/test_sweeps.py` pins this.

`base = lo + int(basis[:12], 16) mod (hi − lo + 1 − threads)`, and threads use `base … base + threads − 1`. `[lo, hi]` is the point's `seed_range`, from its seeded tools' `[card] seed_range`.

`record.assign_seeds` keeps blocks disjoint across a plan: a clash moves up by `threads`, in identity order, so no two points of one plan share events. Pythia does not check its own seeds (L4).

The seed reaches the tool through its folder's `[card]` lines (Pythia's are in its `tool.toml`), after the base card, so a seed set in a card never counts.

| `seed` key | Base | In the identity |
|---|---|---|
| `"identity"` | from the basis, above | `"generator"` |
| an integer, or a quantity targeting `<tool>/seed` | exactly that | `["manual", base]` |
| `"random"` | drawn when the point runs; a complete point keeps the one its `provenance.json` records, and `--rerun` draws again | `"random"` |

With manual seeds, two points of one generator set-up whose blocks overlap without being equal are refused: they would repeat some of each other's events. Every mode records the seed in `provenance.json` and `points.json`, so `heimdall u-rec reproduce` can repeat any point.

## Changing this code

Anything in a point's identity reruns the points it touches, which costs generations: ask first ([invariants](../../rules/invariants.md)), and say so in the commit. Changing the seed basis moves every point's seeds.

`tests/golden/identity_parts.json` keeps `identity.identity_parts` of every point of every fixture config (a point a line, keyed `<A>/<E>|<configuration>|<point>`), and `tests/golden/test_identity_golden.py` plans them all and compares, naming the point and the first key that differs. Binaries are masked (`exe_sha256`, and the `files_sha256` entries under `/build/`) so a rebuilt app does not fail it.

Any change to what an identity hashes fails it; the file changes only with the developer's word and is never regenerated to pass. The parts of the Herwig, MadGraph and Sherpa fixture points hold an absolute path into the cache, so those identities depend on where the cache is (unlike the `{work}` and `{apps}` paths); the golden file masks it, and fixing it would be an identity change.

Why: [decisions](../design/decisions/identity.md).
