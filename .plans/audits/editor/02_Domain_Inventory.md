# Domain coverage to design against

This is an audit inventory of role families and recognition problems, not a second schema or an approved icon design. Code remains the owner. **IN-01 · P3 · supported opportunity:** generate an explicit coverage manifest from these owners before claiming “all standard names and types.” **Closes when:** every current canonical family has an icon/fallback, language decision and fixture; new canonical names make the coverage check fail.

## Roots and folders

The primary unit is one workdir, which need not contain the Heimdall checkout or Himinbjorg. [Root discovery](../../../framework/core/primitives/paths.py#L314) validates a `heimdall.toml` containing `[work]`, walks upward and honors `HEIMDALL_WORK`; a similarly named arbitrary TOML file is insufficient. A multi-root window may contain multiple workdirs with different framework/stack selections.

| Role family | Names to include in icon coverage | Code owner / interpretation |
|---|---|---|
| Authored work | `configs`, `modules`, `datasets`, optional `tools`; `modules/<A>/Rivet` | [setup.FOLDERS](../../../framework/core/offices/setup.py#L53), [work.mk](../../../framework/make/work.mk), [tool roots](../../../framework/core/primitives/paths.py#L582) |
| Work outputs | `results`, `records`, `reports`, `build`, `.cache`, `archives`, `build-images` | [root accessors](../../../framework/core/primitives/paths.py#L383), [library](../../../framework/core/tools/library.py), [image support](../../../recipes/engine/images.py) |
| Remote material | `sites`, `inbox`, `images` | [site](../../../framework/core/offices/site.py), [images](../../../recipes/engine/images.py); fetched results have different edit expectations from source |
| Run structure | `configs`, `points`, `cards`, `live`, `asks`, `logs`, `run`; technical `.presets` snapshots | [RunFolders](../../../framework/core/tools/tools_point.py), [record snapshots](../../../framework/core/tools/record_snapshot.py), [asks](../../../framework/core/execution/asks.py), [workdb](../../../framework/core/execution/workdb.py) |
| Machine roots | `base`, `stack`, `stacks`, `apps`, `venv`, `forge`, `toolkits`, `tools`, `runs`, `sites`, `inbox`, `images`, `pdfsets`; `.pixi`, `.stamps`, `pkgconfig` | [machine.py](../../../recipes/engine/machine.py), [build_stack.py](../../../recipes/engine/build_stack.py), [gjallarhorn](../../../gjallarhorn.sh), [PDF path loader](../../../env/heimdall_env.sh#L289); read-only context for ordinary users |
| Forge internals | `downloads`, `pixi`, `src`, `build`, `logs`, `make`, `tests`, `scratch`, `retired`, `docs` | [build_stack.py](../../../recipes/engine/build_stack.py), [forge_dir](../../../framework/core/primitives/paths.py#L575); do not watch or index these recursively |
| Checkout structure | `framework`, `src`, `recipes`, `env`, `editor`, `docs`, `tests`, `.plans`; framework's `bin`, `core`, `runner`, `schemas`, `standard`, `make`, `plots`, `painter`, `stats`, `reports`, `documents`, `utilities` | Direct directory inventory; useful secondary coverage, not the first user workflow |
| Framework namespaces | `cli`, `errand`, `execution`, `logging`, `offices`, `primitives`, `tools`, `ui`, `watcher`; `templates`, `work`, `starter`, `presets`, `defaults`, `style` | Direct inventory of `framework/core`, `framework/standard`, `framework/schemas`; generic icons may be deliberate |
| Test/docs/build conventions | `fixtures`, `reference`, `integration`, `drills`, `golden`, `cxx`; `client`, `stable`, `live`, `guide`, `setup`, `internals`, `examples`, `design`, `decisions`; `__pycache__`, `.git` | A generic baseline should cover these. Some are protected or generated; icons cannot enforce protection |

The current shipped executable tool folders are `delphes`, `exec`, `hadd`, `herwig`, `madgraph`, `merge`, `module`, `plotmerge`, `pythia`, `rivet`, `rt2yd`, `sherpa`, `whizard`, `yd2rt`, found by enumerating `framework/standard/tools/*/tool.toml`. New tools and toolkit names are data, not reasons to hard-code another extension release. Assignment, errand, point, package, site and Run names are user-defined: provide role-aware views or generic fallbacks, never name real studies in assets or examples.

## Exact names with domain meaning

| Family | Names / recognition | Useful distinction |
|---|---|---|
| Root/configuration | `heimdall.toml`, `machine.toml`, `machine.sh`, `recipes.toml`, `workdirs.toml`, `datasets.toml`, `tool.toml`, `run.toml`, `report.toml`, `plot.toml` | Root marker, machine state, tool declaration, errand, generated drawing or report. Names alone do not determine every TOML role |
| Entry/build | `gjallarhorn.sh`, `Makefile`, `work.mk`, `rules.mk`, `pixi.toml`, `pixi.lock`, `activate.sh` | Environment versus build versus package manager; build commands can write during evaluation |
| Provenance/state | `provenance.json`, `identity.json`, `points.json`, `attempts.jsonl`, `.complete`, `.partial`, `work.db` | [record.py](../../../framework/core/tools/record.py), [workdb.py](../../../framework/core/execution/workdb.py); display recorded state, never infer successful physics from an icon |
| Tool plugins | `render.py`, `backend.py`, `provider.py` | [plugins.load](../../../framework/core/primitives/plugins.py#L20) executes Python. Opening/indexing them must not run them |
| Agent guidance | `AGENTS.md`, `CLAUDE.md`, `HEIMDALL.md`, `SKILL.md` | Navigation and context entry points. Preserve user ownership; generated [context](../../../docs/client/CONTEXT.md) is owned by [docs.context_page](../../../framework/core/cli/docs.py#L430) |

This list scopes candidate exact-name icon overrides. Validate each generated artifact name at its owner before implementation; it does not authorize a global TOML schema association.

## Formats and the right kind of support

| Format family | Evidence / scope | Candidate editor treatment |
|---|---|---|
| Heimdall TOML | Errands, partial imports, presets, work marker, machine, tool, datasets, plots, reports, schemas, recipes/toolkits | Reuse TOML syntax. Select schema by role/root/content; add Heimdall semantics separately |
| Pythia `.cmnd` | [pythia/tool.toml](../../../framework/standard/tools/pythia/tool.toml) | Native grammar, typed settings metadata, particle roles, runner-owned/overridden settings, completion/hover |
| YODA `.yoda` | [hepfiles.py](../../../framework/core/primitives/hepfiles.py), 42 tracked `.yoda` files outside icon assets/plans | Highlight `BEGIN`/`END`, object types/versions/paths, metadata, separators, numeric columns; outline objects and expose read-only summaries |
| YODA containers | `.yoda.gz`, `.yoda.h5` explicitly read by [yoda_text](../../../framework/core/primitives/hepfiles.py#L39) | Distinct compound icons; bounded decompression or native YODA reader. HDF5 is binary, not another text grammar |
| Other tool cards | Herwig/ThePEG `.in`, Sherpa `.yaml`, Delphes `.tcl`, MadGraph `.mg5`, Whizard `.sin` | [tool metadata](../../../framework/standard/tools/) owns extensions and merge semantics; reuse YAML/Tcl, add dialect features only where useful. `.in` is ambiguous; associate by tool reference or opt-in |
| Rivet companions | `.cc`, `.info`, `.plot`, reference `.yoda` | [work build](../../../framework/make/work.mk#L12); navigate analysis ↔ metadata ↔ plots ↔ reference data; add section grammar for `.plot` rather than assume ordinary INI |
| Events | `.hepmc`, `.hepmc2`, `.hepmc3`, `.lhe`, compressed variants | HEP icons, bounded header/event inspection, counts and links. Avoid full indexing of event streams; FIFO paths must never be opened as ordinary preview files |
| Native data | `.root`, `.h5`, `.hdf5`, `.npy`, `.npz` | Binary-aware read-only previews using existing readers; never text-highlight bytes or execute arbitrary ROOT macros on open |
| Additional HEP vocabulary | `.slha`, `.spc`, `.dec`, `.gdml`, Geant4 `.mac`; optional `.pwhg` | Present in current icon overrides/domain scope, not proof of a first-class Heimdall tool for each. Reuse XML for GDML, explore grammars by demonstrated use |
| Authored ordinary code | Python, C/C++ `.cc`/`.hh`/`.C`, shell `.sh`/`.bash`, Make `.mk`, TOML, YAML, JSON, Markdown, SQL, JS, HTML, CSS, `.j2`, `.tcss`, `.patch`, `.ini`, `.def` | Existing language ecosystems; retain C++/Python providers. Add library include paths and domain snippets rather than replace compilers' language services |
| Logs/schemas/jobs | `.jsonl`, `.log`, `.avsc`, Avro products where emitted, `.state`, `.sbatch` | Structured/log viewing, schema navigation, Bash+Slurm directive highlighting. Validate the actual encoding rather than guessing from extension |
| Products and packages | PDF/PNG/SVG/HTML/CSV, `.exe`, `.so`, `.sif`, archives, VSIX, lockfiles | Reuse previews and icons; domain metadata in hovers/views. Distinguish generated products from authored cards |
| Transitional names | `*.partial.yoda`, other partial outputs, compound/compressed suffixes | Visible incomplete state; do not assume every `.partial` is textual or safe to read |

## Coverage boundaries to retain

“Standard” means current canonical layout, declared tool formats and ordinary formats actually used by the checkout; it cannot mean every future user-defined name. All families need a graceful unknown-file fallback. Keep a small domain layer over an ordinary-language baseline. Do not globally capture `.in`, `.dat`, `.C` or every `.toml` in unrelated projects. Static icon themes do not inspect marker contents, provenance or permissions; live role/state needs a separate integration.
