---
id: decisions-architecture
summary: why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live
---

# Decisions: architecture

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V1** The runner is Python, small, standard library only, `rich` optional for the view. Gave up: click, v1's package structure.
- **V2** No in-process event loop: every tool is a process, a module its own program. Gave up: in-process speed, sharded Rivet's 1.67× on 4 threads.
- **V3** Kept from v1: dry-run planning, identity seeds, skip-unchanged, provenance, a live watch, YODA plotting.
- **V4** Dropped from v1: fits, derived histograms, bench and most commands. A fit is a custom tool now.
- **V5** Clean slate: v1 was deleted, not ported, and is consulted through git. Gave up: a working system during the rewrite.
- **V6** Make-native build: pattern rules, `requires:` lines, a flag cache. Gave up: CMake's components, ctest.
- **V7** No C++ libraries carried: a few headers and apps. A later need is met by copying from git deliberately. Gave up: tested library code.
- **V8** Modules are plain programs with `main()`, reading HepMC through `Module.hh`; no base class, no registration macro.
- **V53** One rank table, in `runner/__init__.py`, read by the test that enforces it. v1 checked half its modules: that half held, the other had nine cycles.
- **V60** The core names no tool: what was Rivet's is its folder's hook; custom and module differences are data in `tool.toml`.
- **V61** Tables are data, and duplicates are one: LaTeX commands, legend mappings and the like live in TOML.
- **V73** One C++ kit, `Kit.hh`: one exit-code table the apps and modules share.
- **V90** A key's long notes live in the schema beside `doc`, not in the manual's tables.
- **V91** Generated parts of the docs, held current by a test: what the code states, the docs do not restate by hand.
- **V105** Heimdall is its own repository, split from High-Energy at `split/base`. Superseded in part by V122.
- **V106** Two roots, found, never configured: where the code is, and the work dir. A `$HEIMDALL` naming another checkout is refused.
- **V108** One set of build rules, `framework/make/rules.mk`, used by Heimdall's Makefile and each work dir's.
- **V112** Tests run in a frozen work dir of their own, `tests/fixtures/work/`.
- **V122** Himinbjorg, once the machine root: what a machine built lives outside the checkout. Heimdall holds only what is authored.
- **V127** A study's own layers: style, vocabulary and LaTeX may be a work dir's; plot code moved to `framework/plot/`.
- **V134** One command line: every command is the runner's; the shell script only finds Python.
- **V138** User pages say what they mean without record ids.
- **V52** Tests read frozen configs through a root variable, never the user's.
- **V161** High-Energy became a work dir; its VS Code tooling moved to `editor/`.
- **V213** `hep` → `heimdall` everywhere, a clean break with no alias or fallback.
- **V228** The words Assignment, Errand, Run, addressed `<A>/<E>/<R>`, everywhere.
- **V247** `HEIMDALL_MACHINE` keeps its name beside the other `HEIMDALL_*` root variables, and `machine_root` has no alias, though the thing is Himinbjorg. Superseded by V571.
- **V248** The tests shadow Himinbjorg in `forge/scratch/machine/`, with links to the real stack and apps, so no live setting decides what a test sees.
- **V249** TAB completion is our own, over `cli.parser()`, not argcomplete: a new option completes at once, and a kind of argument is one function. It reads only and writes nothing.
- **V250** TAB offers no live `[N]`, whose numbering needs each run's socket and Slurm's queue, which a completion must not ask. The reply's directive line starts with a colon, so no candidate can be taken for it.
- **V431** A moved name is imported from the module that owns it: no module re-exports another's names for its callers, and a test patches a name where the code looks it up. `statstable` keeps its re-export of `stats.table`, through which the runner reads the statistics table.
- **V432** A file cut into several is one family: one row of the runner's page names every module, and each module's docstring opens on its own part.
- **V433** A file read once a process is keyed by its text, not its mtime: an mtime ticks every few ms, so two writes can share one.
- **V487** Commands are grouped by purpose: the daily ones at the top, the rest in `utils` and four `u-` groups, each keeping its unique name; an old bare name is refused, naming its new one; a stored argv is read in the group form. Amended by V620. Gave up: `-utils` suffixes; argparse's nested subparsers.
- **V488** An assignment's archive is one `.tar.gz`, manifest first, read back whole before anything is cleared; configs and modules copied, never cleared; reinstating refuses a non-empty target and checks every member first. Gave up: zstd; clearing configs; merging into a non-empty assignment.
- **V748** (the developer, 2026-12-23) An archive packs the Runs' logs unless `--no-logs`: what it leaves out is deleted with the folder, and a study's logs were lost that way; they pack to a thirtieth of their size.
- **V571** `$HIMINBJORG` names Himinbjorg (design 19 D6), replacing V247; `$HEIMDALL_MACHINE` was read for a release. Superseded by V621.
- **V620** The names dated 2027-01-01 (`[cluster]`, a tool table's `shards`, `[shard] merge`, `pre`/`post`, bare moved commands, `heimdall cluster`) are refused now, each naming its new spelling, never ignored; `forge/rewrites/old_names.py` rewrites a work dir (design 30). Gave up: a support period.
- **V621** `$HEIMDALL_MACHINE` set with `$HIMINBJORG` unset is refused by every loader and `paths.himinbjorg()`, and no loader exports it: read, it would name a root the old name never meant (design 30). Supersedes V571's release. Gave up: guessing the root.
- **V625**, **V626** Heimdall 3 was built beside Heimdall 2, its modules copied until the switch, a test naming a source that had changed. `framework/runner/` stays as a shim for notebooks and tool folders: `errors`, `formats`, `results`.
- **V641** A tool's outcome keeps the shape Heimdall 2's had, so provenance written by either reads alike.
- **V682** What draws and reads no plot TOML is `painter/`, the rest `plots/`. **V683** `reports/` stands above both.
- **V691** The results API stays in the core, so a notebook needs no drawing code.
- **V702** Commands run on the base's Python or `$PY3`; one without its packages is refused, naming the command that makes it.
- **V634** The recorded plans are compared, identities and seeds with them, whenever the apps' digest is the one recorded. **V640** Products are compared by their raw sums exactly and by every other number within 1e-6: which Rivet copy gets an event follows the timing.
- **V680** Tests run under a memory cap: a runaway one ends itself, not the machine.
- **V694**, **V695** The drills break real Runs, on a cluster or on an emulated Slurm, in the repository like any test.
