---
id: verify
summary: how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point
code: framework/core/offices/doctor.py, recipes/engine/verify.py
---

# Verifying a machine

```bash
source gjallarhorn.sh
heimdall u-env stack doctor                       # what every package can do; libraries that no longer resolve
heimdall utils build --framework
taskset -c 0-5 nice -n 10 python -m pytest -q tests     # then with -m slow, alone
```

- **Each package, as built:** its `[[<package>.verify]]` checks run right after install (versions, features, Python modules, a short run); a failure fails the package. `heimdall u-env stack doctor` runs them all on demand, and its `tex` rows check the documents' TeX: `in use` (Heimdall's TeX Live or the system's), latexmk and each engine, each engine's files.
- **The support matrix:** `heimdall u-env stack doctor --record` writes a machine's row to `recipes/support/`: platform, date, revision, versions, every check that did not pass. `--matrix` prints them. A platform is supported as far as its last recorded run says.
- **`tests/recipes/test_stack_build.py`** checks plans, the full dry run, and the downloader against a local server.

## A cluster

`tests/drills/run.sh <site>|emulated [drill …]` breaks real Runs of `Demo/jets single` on a site, or on an emulated Slurm here, and says whether each came through: a foreman stopped past its lease and continued, one cancelled, the overseer's job requeued, two shards of a point at once, a watcher killed, a second overseer held back, a Run longer than its jobs' time limit. It adds a line a drill to `<Himinbjorg>/forge/drills/report.md`. Before it, [the probe](cluster.md#the-probe).

## The physics

To prove a new install matches an old one, keep a reference point's `provenance.json`, cards and YODA, then in a scratch work dir with the fixture's `configs`, `modules` and `datasets`:

1. Plan it with its seed pinned and diff the cards, comment lines aside: `-D cfgs.default.seed=<seed> --points <name> --plan`.
2. Run it. σ and each histogram's entries should match what the provenance says; a different binary means a different identity, so compare numbers, not hashes.
3. A byte difference on a new compiler is a decision to make, not automatically a fault.

Details of a run, and where its numbers live: [provenance](../internals/provenance.md).
