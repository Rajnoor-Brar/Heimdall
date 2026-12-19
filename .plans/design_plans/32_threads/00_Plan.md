# Design 32: threads per tool, declared by the tool's folder

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's spec of 2026-12-20 (below). **Status: written 2026-12-20; shelved the same day by the developer, its gate (T1–T4) unanswered.** Nothing is built. Taken up again only on the developer's word.

## The spec (the developer's words, 2026-12-20)

- A tool's threading (its key, its value, its target, whether more threads need more seeds) is defined in the tool's own configuration (its folder).
- `threads` is a value a tool of the chain, or one value for all.
- `0` or unset: the default behaviour, one thread.
- A tool whose folder defines no threading ignores `threads`.

## Context (read from the code, `main` at `d4e4f18d`)

- **`threads` is one number a point** (`config.py:536`, `plan.threads`), a built-in quantity (`framework/schema/quantities.toml:61`), so it can be varied by point but not by tool.
- **It reaches a tool only through the master** (`quantities.builtin_mappings`, `quantities.py:232`): the tool folders' `quantities.toml` merged (`load_master`, `:138`), overlaid by an errand's `[file].master`. Only Pythia maps it: `threads = { key = "Parallelism:numThreads" }` (`framework/tools/pythia/quantities.toml:14`).
- **Its seeds are the folder's already:** `[card] seed` for every seeded tool, and `[card] seed_parallel` (Pythia's alone, `tool.toml:35`), written when `threads > 1` (`tools_argv.py:414`) with `seed … seed + threads − 1`.
- **It is in every identity and seed:** `identity_parts` (`identity.py:27`), `seed_basis` (`:78`, hashing `threads` at `:91`), and the seed range left for a block of `threads` (`seed_of`, `:73`; a manual seed's check, `:66`).
- **It counts in a point's cores** for every tool with `produces_events` (`tools_point.cores_parts`, `:283`), and `threads + 1` for an integrated program (`:287`).
- **One source a key:** a tool's own `settings` cannot set `Parallelism:numThreads` beside it (`tools_argv.claim`, `:48`).
- **The gap (I-282):** Sherpa and Herwig have `produces_events = true` and no mapping. At `threads = 4` such a point's identity and seed range move, and it counts 4 cores, while the generator runs one thread on one seed. Nothing says so.
- **`0` is every core today**, resolved at plan time (`config_chain._resolved_threads`, `:372`), refused on Slurm (`cluster.py:390`). Read on 2026-12-20: the 4 registered work dirs use 1, 4, 6, 8, 12, 14, 16 and 20, never 0.
- **Pythia's own default is every core** (`Parallelism:numThreads = 0`; `src/PythiaRun.hh` L4). So "the default behaviour" must be written as 1, never left to the tool.

## The design

**A tool folder's `[threads]`** (`tool.toml`), replacing Pythia's line in `quantities.toml`:

```toml
[threads]
key     = "Parallelism:numThreads"   # a mapping, in a quantity's forms (key, flag, option, config)
seeds   = "per_thread"               # "one": one seed whatever the count; "per_thread": seed … seed + N − 1, by [card] seed_parallel
cores   = "threads"                  # how it counts in a point's cores: its threads (today's rule)
```

A folder without `[threads]` takes no threads: its tool ignores `threads`, takes one seed, and counts as one core (a generator) or as today (any other tool).

**The key**, in `[errand]`, a configuration, or `-D`:
- `threads = N`: every tool of the chain whose folder has `[threads]` runs N; the others ignore it.
- `threads = { <tag> = N, … }` (T1 a): the named tools run their N, the others 1. A tag not in the chain is refused, naming the nearest; a tag whose folder has no `[threads]` is a Notice `threads.ignored`.
- `0` or unset: 1 (T2).

**Seeds:** a point's seed block is the largest of its seeded tools' needs (N for `per_thread`, 1 for `one`). The seed range, the manual seed's check and `seed_parallel` read the block, not `threads`.

**Cores:** each step counts its own threads by its folder's `cores`. I-282 closes: a Sherpa point counts one core.

**The identity (T3 a):** a point whose threads are one number hashes `"threads": N` and takes its seed block from N, exactly as today, so no existing point reruns. Only the table form hashes the table, resolved by tag.

## The gate

A "yes" accepts each (a).

- **T1 · The per-tool form.** The chain is a nested list (`chain = [["pythia", "rivet"], "yd2rt"]`), and its alternatives (`"@generator"`) and copies change what stands at a place.
  - (a) **Recommended.** A table by tag, `threads = { pythia = 8 }`, as `[errand.chain_weights]` is (design 31 · 04). It survives a reordered chain, an alternative and a copy.
  - (b) A list in the chain's shape, `threads = [[8, 1], 1]`. Your word "list"; it breaks when the chain changes.
- **T2 · What `0` means.** Today every core of the planning machine; no registered work dir uses it.
  - (a) **Recommended.** `0` is unset is 1, as your spec says. An errand that still says 0 plans 1, with a Notice `threads.zero` (it meant every core before) until round 65's switch.
  - (b) `0` refused, naming 1.
- **T3 · The identity.** Changing what an identity hashes is ask-first.
  - (a) **Recommended.** Every existing point keeps its identity and seed: one number hashes and seeds as today, even for a Sherpa point at `threads = 4` (its seed range stays narrowed by 4; only its cores count drops to 1). Only a table hashes anew.
  - (b) Clean: hash each tool's resolved threads always. Every point of a chain with a tool that ignores a `threads > 1` reruns (a Sherpa or Herwig point at 4, say), and the old seeds' quirk goes.
- **T4 · Where and when it is built.** Until round 65's switch, `overhaul`'s planning is a golden copy of `main`'s (`tests3/golden/test_plans.py`).
  - (a) **Recommended.** A round of its own in the new tree right after the switch (round 66), against `tests3/golden`'s identities, which T3 a keeps.
  - (b) On `main` first, then ported (as round 63's P0c): sooner, but it changes planning under the studies running on `main`.

**Assumptions** (correct any):
- A1. `threads` stays a built-in quantity: one number may still be varied by point. A table is not varied (refused when varied).
- A2. The integrated program's `threads + 1` reads the threads of the generator it runs.
- A3. Other folders gain `[threads]` only when a tool is known to thread and its seeds are known (MadGraph's `nb_core`, Whizard's OpenMP): fog, each its own issue.
- A4. Slurm's refusal of `0` goes with T2; `[slurm] cpus` and V663's `slots` read the new cores.

## Decision log

| | Decision | Why |
|---|---|---|
| D1 | The threading is the folder's `[threads]`, Pythia's mapping moved there | the developer's spec |
| D2 | A tool without `[threads]` ignores `threads` and counts one core | the spec; closes I-282 |

## Not yet specified

- The round's steps, once T4 is answered.

## Always / Never

- Always: one source a native key (`claim`); the seeds are each tool's folder's.
- Never: a tool's thread count left to the tool's own default; an identity changed beyond T3's answer.

## Progress

- 2026-12-20: written from the developer's spec; T1–T4 open.
- 2026-12-20: shelved by the developer.
