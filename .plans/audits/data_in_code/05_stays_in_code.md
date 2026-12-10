# E1 · What stays in code, and why

The test: **does code branch on the word, or call the thing?** A keyword that an `if`, a dispatch or a state machine reads is part of the program, and moving it to a file only adds a second place to keep in step with it. Cosmetic data is what a reader sees and no code branches on.

## Must stay: code branches on it, or the value is the code

| Where | What | Why it stays |
|---|---|---|
| `runner/cli.py:466` `HANDLERS`, `runner/cli_runs.py:440` `VERBS` | command → function, state → (key, verb, confirm word, **lambda**) | holds callables; the key and verb words are the prompt's interface and travel with the handler |
| `runner/runs.py:48-66` `VERDICTS`, `STATES`, `STAGES`, `GIVES_TURN`; `runner/house_status.py:771` `STATES` | the words of a run's and a point's state machine | the queue's turn rule, the listing and `--state` all branch on them. `palettes.toml [terminal.state]` already holds their *colours* keyed by the same words (the right split). Closing check: a test that every `runs.STATES` word has a `[terminal.state]` colour or a stated "uncoloured" |
| `runner/events.py:67` `KINDS` | the event contract: kind → required fields | the protocol a tool speaks; `Bus.emit` checks against it. Keep with the code that emits; a tool's own kinds grow through `foreign` |
| `runner/__init__.py:8` `RANKS`, `:28` `PLUGINS_MAY_IMPORT` | the import ranks and what a plugin may import | 192 leaves of pure data, but an architecture rule that `tests/runner/test_imports.py` and `docs` read as Python (`code.md`'s first rule). Movable to TOML, with no reader gained: **leave** |
| `runner/tools_folders.py:38` `CARD_STYLES`, `plot_figures.py:44` `PLACEHOLDER`, `runs.py:62` `ID`, `knowledge.py:85-92` `_ID`/`_PLAIN` | keyword sets and regexes that branch or parse | a regex is code |
| `runner/paths.py:604` `ROOTS` | key → function of the assignment | lambdas |
| `plot/engine/fit.py:18-21` `FUNCS`, `NAMED`, `POLYS`, `OPS` | the fit expression language | `NAMED` formulas are evaluated by the parser beside them |
| `plot/engine/page.py:25-48` `PAD_KINDS`, `NORMALISE`, `FIT_KEYS`; `plot/mpl/meta.py:8` `FIELDS`; `plot/mpl/backend.py:561` `CORNERS`, `:1567` `RIGHT`, `:278` `_INTEGER_SHIFT`, `:41` `_FONTS`, `:40` `_LINES` | Heimdall's word → matplotlib's | a backend's translation table: a second backend would carry its own |
| `runner/house_render.py:11` `SGR` | style name → ANSI code | a terminal protocol; the names are already data in `palettes.toml` |
| `runner/runs.py:46,67,70` `CLUSTER_VAR`, `ID_VAR`, `RESUMES_VAR`; `events.py:75` `CHECK_VAR` | environment variable names | an interface; a rename is a code change |
| `runner/cluster.py:64` and `runner/cluster_probe.py:56` `ACTIVE`; `cluster_probe.py:54` `NETWORK`, `:39` `OPTIONS`, `:42` `DEFAULTS`; `:44` `HOSTS` (two URLs) | Slurm's state words, file-system types, `sbatch` flags | Slurm's own vocabulary, branched on. **Dedupe:** the two `ACTIVE` sets are identical (checked), so one definition, imported. The `HOSTS` URLs are a probe's reachability targets and `$HEIMDALL_PROBE_HOSTS` already overrides them |
| `src/`, `recipes/patches/` | C++ and patches | code and code |

## Cosmetic but best left: moving it buys nothing yet

- **Help text in the parser** (`cli_parse.py`, `groups.py:14,23` `GROUPS`/`ABOUT`, `house_explain.py:23,84` `TITLES`/`TABLE_TEXT`, `cli_parse.py:630` `NOT_PREFERENCES`' reasons). `writing.md` names `cli.parser()`'s help as the *one owner* of a command's arguments, so they are in the right place. Only the repeats are findings: the keep words (`cli_parse.KEEPS`, `paths.KEEP_WORDS`, `KEEP_HELP`) and `library`'s actions twice, both in `I-200`.
- **`plot/mpl/backend.py:48` `LAYER`** (z-order of a frame's parts, "the developer's word, round 25") and `:44` `_PALATINO` (font fallback names). Cosmetic and tunable, but a z-order is an ordering the backend's drawing code relies on, and the font list is one line. Move only with a [plot.mpl] section if a user asks to tune them.
- **`runner/status.py:62` `_UNITS`, `plot_pages.py:109` `SCAN_LABELS`, `paths.py:84` `WORK_TABLES`, `plotdoc.py:171-196` `HEADERS`/`ORDER`/`MEMBER_ORDER`**: the document writer's order and a parser's units; read by the code that writes and parses them.

## A date in three places (P3, confirmed)

`runner/groups.py:3` (docstring), `:40` (comment) and `:144` (the message a user sees: "the old name goes on 2027-01-01"). One constant `REMOVED_ON`, the message and a test that fails after that date reading it.

## Ask first (an invariant), not moved by this audit

`runner/serials.py:226` `TOOL_PARTS` (8 entries): not read to the end. If it feeds `identity.identity_parts` or `seed_basis`, changing where it lives is changing what an identity hashes (`invariants.md`, *Ask first*). Read it before anything near it is proposed.

## A bigger finding the sweep surfaced, outside this audit's question

The runner core names a tool in code: `plot_data.py:116` `RIVET_PREFIX = "rivet:"`, `plot_data.py:109` and `hepfiles.py:117` call `rivet-config`, `plotdoc.py:415, 850` and `plot_checks.py:53` test for `rivet:`. `code.md` says "the runner core never names a tool". Not data-in-code, so not scoped here; recorded so it is not lost.
