---
id: decisions-chain
summary: why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders
---

# Decisions: the chain and tools

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V15** After-all-points tools go in `post`, handed a points manifest.
- **V16** Fan-out is a list-valued `output` on a producer. Gave up: a general tee.
- **V18** Rivet sources may be `modules/<A>/Rivet/<x>.cc` or `modules/<A>/Rivet_<x>.cc`.
- **V21** Standard configurations for custom tools. Superseded by V126.
- **V24** A `pre` stage runs once before every point; its identity is part of every point's.
- **V31** `shards = K`: K Rivet processes, events dealt among them, merged by the folder's merge tool. The chain is unchanged. Its name superseded by V568 (`copies`).
- **V33** The integrated program runs Pythia as App_Pythia does, through shared headers.
- **V34** Several Rivets in one process: `rivet_threads`, fed first-free from one queue.
- **V63** One Pythia core, `PythiaRun.hh`, shared by App_Pythia and the integrated program.
- **V77** `heimdall u-rec reproduce` replans a point from its provenance and refuses unless the identity matches.
- **V125** A tool folder is found nearest first: work dir, Himinbjorg, Heimdall.
- **V126** One context file per point; exec and module are ordinary folders; module settings are checked.
- **V146** A tool folder names its packages. Three nouns: a package (a recipe), a library, a tool.
- **V148** `// requires: pkg:<name>` links any library pkg-config knows; `path:<command>` asks for a program.
- **V187** A point keeps the commands its tools were given, and its context file.
- **V568** `shards` on a tool table is `copies`, read until 2027-01-01 and said once; both refused. The copies' folder stays `shards/`, as it is in every such point's identity. Gave up: renaming the folder, which reruns every point with copies.
- **V572** A folder's `[shard]` is the shard handler's table; the old `[shard] merge` (now `[copies] merge`) is told apart by its keys and read until 2027-01-01. A mode may carry `args`. Gave up: refusing the old form before every alias's date.
- **V573** A sharded configuration's point is planned as its shards, each a point named `<point>/shards/<tag>`, and a merged point whose chain is its merges, a group a level, then what runs once; its identity holds its shards' and the tree. Gave up: `post.plan_combined`'s group, planned after its points.
- **V574** A shard is the unit a run schedules; whoever completes a point's last shard merges it under the point's lock, `merge_left` the rest. `merge.json` holds the tree and counts; an `append` whose count is not its inputs' sum fails the point, its shards kept. Gave up: a merge stage after every point.
- **V590** The pre and post tools are written at the chain's ends, `{ before }` and `{ after }`, read into the same stages, so nothing planned, hashed or run moves; `pre`/`post` read until 2027-01-01. Gave up: a scope on the tool table, which hides the order; deleting post, since a post tool sees every point.
