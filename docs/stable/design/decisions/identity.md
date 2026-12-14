---
id: decisions-identity
summary: why identity, seeds and skipping work as they do
---

# Decisions: identity and seeds

- **V9** Identity is per point: no shared generation, no Rivet multiplexing. Gave up: cheap analysis-option sweeps.
- **V12** `serial` is a folder prefix only; identity alone decides skipping.
- **V22** Seeds follow the generator's identity, not the point's, so one set-up gives the same events in any configuration.
- **V36** `parallelism` is in no identity or seed, so a point's result equals its one-at-a-time result.
- **V39** Seeds may be `identity`, `manual` or `random`; `identity` keeps its old identity text, so nothing reruns. Overlapping manual blocks on one set-up are refused.
- **V57** A completed point writes `identity.json`; `--why` diffs it against the plan. The hash itself did not change.
- **V137** Fingerprints name no folder: paths are portable in the identity, so moving a root reruns nothing.
- **V244** The golden file masks the Herwig, MadGraph and Sherpa fixtures' cache path, which makes their identities depend on where the cache is; fixing that would be an identity change.
- **V245** The points library's key drops every card comment line, so the identity is unchanged and nothing reruns. `record.FORMAT` stays 1: an older Heimdall takes a library point as stale. Superseded by V271, V272: the key is the identity, format 2.
- **V246** The library is a flat `library` key, not a `[points]` table. `"fill_only"` (`"only"` until 2026-11-30) keeps the Run's logs and its accounts (its launches, V619) in its records, as built (the gate's Q13). `prune` and `adopt` are dry runs unless `--yes`; `adopt` judges a point by its recorded parts.
- **V263** A link into the library makes a point a library point; the link is the record of the adoption, so the config need not say `library = true`.
- **V264** An Errand's folder in `results/<A>/<E>/` is a Run only when it is none of `compare`, `plots`, `statistics`.
- **V267** Adopt rewrites the Run's plot document with the keys, and a library point whose link names another entry is judged by that entry.
- **V271** The identity hashes what the tool reads, its final config before seeds, and no file's raw bytes. One physics is one identity, and a point's name is in none, so the library key is the identity (developer, gate of 2026-11-09).
- **V272** Records are remade into format 2 once, never read in two forms. The runner keeps no old-identity code. `records upgrade` stops at format 1, so a file is never marked as holding identities it does not.
- **V273** A prepare cache keys on the final config, so it is rebuilt once after this change and never for a comment (developer, gate of 2026-11-09).
- **V274** A tool reads its final config and nothing else: App_Pythia's argv is `{card}`. The base cards are the runner's sources, never the tool's input (developer, 2026-11-10).
- **V275** A work dir's records are remade once into the new identities, proving each library entry against the Run that made it. Of entries that become one physics the most linked stays pooled; each other stays its Run's own (`<name>.adopted-duplicate`); unlinked entries go.
- **V316** A point's own folder is decided at plan time, from its records folder (`points/<name>`), and keeps the point its Run's own until `heimdall u-lib adopt` pools it; nothing is adopted automatically, and no library key changes.
- **V317** A pooled point whose entry holds only its lock (`.lock`) is `to run`, not `incomplete`: the lock of a pooled point is in its entry, so taking it begins nothing.
- **V318** `library` defaults to `true` (no flag, no migration): a key is a point's identity, unchanged, so nothing reruns because of the flip, and no file of an existing Run is moved.
- **V319** The own-folder line is said once a run (before the library's links are made) and by `--plan`, and names `heimdall u-lib adopt`; nothing is adopted for the user.
- **V320** `--rerun --plan` lists, from the index, the entries this rerun replaces for other Runs, an entry by its key's 16 digits; the run's start keeps its line a point.
- **V321** `heimdall cluster` says the flock caveat once, for a submission and a dry run, when any configuration pools; `--status` and `--cancel` do not.
- **V449** `existing_only` plans an absent point and never runs it: the sweep keeps its shape for sets, marginals and the plot document, and a later `library = true` run fills exactly those points.
- **V450** `existing_only` generates nothing, a pre stage included: it is the mode for drawing what is already made, and a run that would make anything is refused rather than quietly turned into `true`.
- **V460** Inert keys stay in the card and out of the identity: a tool folder declares them (`[card] inert`, the append style's alone), since only it knows which keys only show or count. Pythia's `Init:` is `Init:show*`: `Init:plugins` and `Init:reuse*` change events.
- **V461** A prepare step's `.cache/` path hashes as `{prepared}`, and as `{prepared:<tag>}` in another step's parts (the developer's answer, 2026-11-30), with the inert keys in one identity change (I-135).
