# Implementation: the restructure audit's rounds

Written 2026-11-16 from [the restructure audit](../audits/restructure/00_Index.md) and the developer's gate answers of the same day. **Stages 2 and 3 in one session** (`docs/rules/work.md`: an audit whose decisions the gate settles). **Approved 2026-11-16:** the developer answered the first gate in chat and accepted every recommendation of the second (G1–G8) and the assumptions as listed.

**Every round is written now** (G8, revised the same day on the developer's word: "Make implementation plans cover audit properly. And properly provide enough specs for an agent work with"). Each round is decision-complete against `fc70439`, and its own first step re-reads its files at their current lines. The third gate (N1–N11) holds the questions that writing the rounds raised. A round is built only on the developer's order to build it.

## The first gate, as answered (2026-11-16)

Every recommendation of the audit's gate was taken (`yes to rest of gates`), with three notes that the second gate takes up:

| Id | Answer |
|---|---|
| Q1.1 | Stages as units, `run` walks a list of them, `heimdall stats` back as a command |
| Q1.2 | One stage key and `--stages`; the old switches gone. **Note:** how does `heimdall plot AER` know to make stats or a report too: flags only, or errand keys as well? → G1 |
| Q2.1 | The command set of the audit's file 02: `score`, `deck`, `migrate`, `records`, `doctor` and `make` gone |
| Q2.2 | Aliases, **in flag form**: `runs -w JOB` watches and `runs -s JOB` stops; `heimdall watch JOB` is `runs -w JOB` (and `stop` is `runs -s`) → G7 |
| Q2.3 | `plot RUN… [--with FILE.toml]`; `--across` a target; `--style-sync` becomes `--with … --keep` |
| Q2.4 | `--plan` and `--yes` everywhere; `--dry-run` and `--apply` gone |
| Q3.1 | `--queued-to JOB` means last in JOB's queue |
| Q3.2 | `stop` (running; followers then start, `--hold` keeps them waiting), `cancel` (queued), `forget` (the list only) |
| Q3.3 | `--priority` and `prioritise` as the audit's 03 designs them |
| Q4.1 | The live view fitted to the terminal |
| Q5.1 | mpl drawn from the page document and `base.toml`; mkhtml's look is the preset `heimdall:mkhtml`, **not** the default |
| Q5.2 | All of 05's matplotlib rows now; secondary axes later |
| Q5.3 | Secondary axes in both backends, later (Postponed) |
| Q5.4 | `presets/palettes.toml`; `distinct` is the default |
| Q6.1 | Scorched earth: old keys are unknown keys; no rename tables, no `migrate`; `code.md`'s rule replaced |
| Q6.2 | (a) The work dirs' old files rewritten once by a script outside the package, dry run first → G5 |
| Q6.3 | `[plot]` regrouped by object, in its own round after the mpl round |
| Q8.1 | *job* (`JOB`) and *Run* (`RUN`) as two words. **Note:** make AE (`<A>/<E>/`) and AER (`AE/<NN_Name>/`) recognised vocabulary too → G3 |
| Q8.2 | The override is `-D KEY=VALUE` |

## The second gate: questions that depend on the first (answered 2026-11-16: every recommendation)

"Yes" to a question takes its recommendation.

| Id | Question | Recommended, and why |
|---|---|---|
| **G1** | **How `plot AER` knows to make statistics or a report too.** Flags only: `plot`, `stats` and `report` each do their own stage, and `--stages LIST` on all four commands widens that (`plot AER --stages plot,stats,report`). `[errand] stages` (and a configuration's own `stages`) is read by `run` only, and by `runs --again` as recorded. The `--with FILE.toml` file holds the look only, and an `[errand]` table in it is refused. | **Flags only.** The errand keys say how the Run was made. A redraw that followed them would rerun a six-minute statistics pass (I-168) that nobody asked for this time. |
| **G2** | **"Stage" already has two meanings.** `model.md` says a stage is "tools run once rather than per point: pre, post, a combined group", while `run --stages` lists `pre, points, combine, post, plot` (`cli.py:986`). Make a stage one step of a job, seven in order: `pre, points, combine, post, plot, stats, report`. `[errand] stages` defaults to all but `report` (today: `plot` and `stats` default true, `make_report` false). The model page's row is rewritten, and tools run once are called "pre and post tools". | **Yes.** `--stages` and `cluster` already use the word this way, so the change is to the docs and not to the code. |
| **G3** | **AE and AER as words.** **AE** is `<A>/<E>`, an errand's Runs, and **AER** is `<A>/<E>/<R>`, one Run, with `<R>` = `NN_<label>`. They become the metavars and the words of help and messages, with a glossary line each. "Run" stays the noun and `JOB` is the registry's word. `plot`, `stats`, `report` and `status` take an AE as "each of its Runs"; `rank`, `diff` and `tag` take an AER only. | **Yes.** |
| **G4** | **v3's `[errand] run` key,** which picks the configuration, is renamed `configuration` (the model's word) in the same rewrite that removes v2. The alternative was `use`. | **`configuration`.** It frees "run" for the command alone, and it lands in round 03's rewrite, so it adds no second rewrite. |
| **G5** | **Scorched earth breaks the work dirs at every key change, not once.** Round 01 respells `[heimdall.run] queued-to`, 03 removes v2, 04 removes `[errand] plot`/`stats` and `[plot] statistics`/`make_report`, 05 renames CLI options that `[heimdall.<command>]` tables mirror, and 09 regroups `[plot]`. Each such round ends with **the work-dir rewrite** below: a dry run, a pause for your word only if it finds a change, then a backup and the write. | **A rewrite per round.** The work dirs stay usable after every round, and no legacy reader ever exists. The alternative, not running the work dirs until a single rewrite at the end, freezes your studies for the whole sequence. |
| **G6** | **What the rewrite covers:** errand files and cards under `configs/`, every Run's snapshot `records/…/<R>/config/`, plot documents `results/…/<R>/plot.toml`, and record files lacking `format`. It uses today's converters (`migrate.v3_text`, `plotdoc.upgrade`, `migrate.upgrade_file`) called by a throwaway script under `forge/rewrites/`, before round 03 deletes them. | **Yes.** |
| **G7** | **`runs`' actions, all flags, each taking a `JOB`:** `-w/--watch [JOB]`, `-s/--stop [JOB]` (with `--hold`, `--no-wait`), `--cancel`, `--forget`, `--dispatch`, `--prioritise`, `--resume`, `--again`, `--resume-queue`, `-i` (the prompt), and `--jobs JOB M`. `heimdall watch [JOB]` and `heimdall stop [JOB]` are aliases. A config as a target, `--pid` and `watch`/`stop -i` go. `watch --file` becomes `runs -w --file EVENTS.JSONL`. With no JOB, `-w` takes the latest live job and `-s` your only running one, as today. | **Yes.** Today's flags remain where they are. |
| **G8** | **The order of the rounds** (table below). Rounds 01 and 02 are written in full now. Rounds 03–11 are rows here, with their decisions bound, and each folder is written at its pickup against the code as it stands then. | **Yes.** Each round rewrites code the next one reads, so steps written now for round 09 would be steps for code that will no longer exist. |

**G8, revised 2026-11-16 on the developer's word:** the order stands, and every round is written now. The risk G8 named (steps for code that will have moved) is met in three ways:
- each round's line numbers are `fc70439`'s, and step 1 of [How a step is done](#how-a-step-is-done) re-reads them;
- a round whose code was reshaped by the ones before it opens with a measuring step that redraws its maps (06's P1, 09's P1, 10's P1, 11's P1);
- a decision that the code at pickup contradicts comes back as a question with its evidence (`AGENTS.md`).

**Assumptions** (correct any now):
1. The two work dirs are the ones in `~/Himinbjorg/workdirs.toml`. Each rewrite names them in the round's files as "work dir 1" and "work dir 2" in that file's order, never by name.
2. A work dir that is a git repository with uncommitted changes in a file the rewrite touches is not written: that round's rewrite step goes `blocked`.
3. Backups go to `$HEIMDALL/forge/backups/<round>/`, one tarball per work dir. `forge/` is disposable, so each round's report names the tarball and you delete it once satisfied.
4. Nothing outside Heimdall scripts `heimdall runs --forget` or `heimdall watch CONFIG`.
5. With `heimdall:mkhtml` not the default, every `backend = "mpl"` page changes look to `base.toml`'s. Round 08's rewrite does not add the preset to your configs.
6. Two `--queued-to` submissions at the same moment are serialised by a lock file in the registry, so "last in the queue" cannot fork again (this is a fact about the code to build, not a choice).
7. "Prioritise" is spelt the British way, with one spelling and no alias.

## The third gate: what writing the rounds found (answered 2026-11-16: every recommendation, N8 widened)

Asked and answered 2026-11-16, in chat. "Yes" takes the recommendation. The developer took every one, and widened N8 with alpha (its row). N4 is unused: it was withdrawn while planning, and the numbers were kept so the rounds' references stay true.

| Id | Question | Recommended, and why | Round |
|---|---|---|---|
| **N1** | **Delete `tests/reference/v2_configs/`** and the tests that read it. It is a change to `tests/reference/`, which is ask-first. | **Yes.** It holds only the v2 dialect that round 03 removes: a test of it would test a refusal by its content. | 03 |
| **N2** | **The rewrite also covers report recipes and statistics tables of formats 1 and 2**, which G6 did not name. | **Yes.** Both are read by today's code through a translation that round 03 deletes, so a work dir holding one would break. | 03 |
| **N3** | **A ⏸ after the design step of rounds 09 and 10:** the `[plot]` tree (09's P1.1) and the word table (10's P1.1) wait for your word before any code. | **Yes.** Each is a naming you will live with, and the drafts in the plans are drafts. | 09, 10 |
| **N5** | **`--style-sync` becomes `--with FILE --keep style`:** `style` is one more word of `plot`'s existing `--keep WHAT` (`cli.py:146`, where `cache` keeps the card checks). Q2.3's bare `--keep` would give the option two meanings. | **`--keep style`.** One option, one meaning (I-70). | 04 |
| **N6** | **I-36 (a `heimdall plan` command, decided 2026-10-25) is closed as superseded by Q2.4** (`--plan` on every command). | **Yes.** The newer decision covers it, and two ways to look would contradict Q2.4. | 05 |
| **N7** | **A registry entry whose recorded command line no longer parses** is refused by `runs --resume` and `--again`, with no translation of old flags. | **Refuse.** A translation is a rename table, against Q6.1. The refusal gives argparse's message and the hint to run it anew (`heimdall <command> <target>`, from the entry). | 04, 05 |
| **N8** | **A colour is `#rrggbb` in both backends, and a marker is a name in both.** ROOT's colour names and marker numbers are rewritten in the work dirs, not kept. | **Yes**, and the developer added: "also look into supporting alpha value (rrggbbaa) where they make sense (in case of conflict, any explicit transparency settings would override)". Round 08's P2.6 makes every drawn colour `#rrggbb` or `#rrggbbaa`. An explicit alpha key wins over a colour's alpha, which wins over a default nobody set. | 08 |
| **N9** | **`axes.scale`'s `symlog` and `logit` are drawn by Paint too,** through its transform. The audit's 5.3 row says "Paint: log and linear only", which contradicts its own 5.2 rule. | **Both backends.** The prompt's rule decides between the audit's two lines. | 08 |
| **N10** | **`docs/rules/invariants.md` names `record.identity_parts` and `record.seed_basis`.** Round 11 moves them into `identity.py` (I-50), so the rule's names change in that commit, and nothing else in the file does. | **Yes.** The rule binds the functions, not their module. A stale rule is the worst stale doc. | 11 |
| **N11** | **Two caches beyond the audit's 7.2,** which proposed leaving them: `runs -s` asks the watch sockets once (round 01), and `cli._options()` builds the parser once (round 11). | **Yes.** `_options()` builds the whole parser twice a command on top of `parse`'s own, which counts against I-167's 300 ms. The socket query is fixed by the same step that rewrites `stop`. | 01, 11 |

## How a step is done

Every round's "How a step is done" links here and adds only what is its own (its live doc, its builds).

1. **Read** the step's files at their current lines. The plans' line numbers are `fc70439`'s, and the rounds before have moved them.
2. **Write the test first** and see it fail on the old code. Paste the failure's last lines into the step's log.
3. **Make the change,** then run the step's named check:
   - load the stack first: `source gjallarhorn.sh`;
   - run every suite and build under `taskset -c 0-5 nice -n 10`;
   - run pytest directly, one session at a time, and never `make test` (it runs `make all`);
   - never run `heimdall build --framework` with no target, or `--tests`, since both make `all`, which can rebuild `App_Pythia` and `App_yd2rt`.
4. **Write or update the round's live doc** (its plan names it) in the same commit. Stable pages are not edited. What they say that no longer holds goes in the live doc's **No longer holds** and **Stable pages need**.
5. **Regenerate** what the step changed the source of, by [the commands below](#the-regeneration-commands), and commit the generated files with the step.
6. **Commit** one concern, staged by path (never `git add -A` or `git commit -a`). Never push.
7. **Mark** the step `done`, in its file's log and in the round's Progress. Mark an audit finding ` · closed <round>/<step>` beside its heading once every step it maps to is done (`work.md`, "While it runs").

At each phase's end, run the fast suite once: `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`. At the round's end, also run the slow suite, alone: `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`. Inside a phase, a step may leave a test outside its own check red, when the next step of that phase is what turns it green. Its log says which.

### The stop rule

A check that fails outside the step's own scope is not fixed in the step:
1. Write an entry in the round's `Implementation_Issues.md`, holding the output, the step it blocks and what it touches.
2. Mark the step `blocked` and go on with the next step that the failure does not block.
3. Restore nothing (`invariants.md`).

A decision the plan does not cover goes in the round's `Implementation_Notes.md` (date, step, why, where), taking the choice nearest to the audit's text. It never covers an ask-first item (`invariants.md`). If one is reached, the round stops there and writes the state reached.

**A ⏸** stops the round at that step. Its Progress says what was reached and where the developer looks. The round goes on only on the developer's word in chat. Every ⏸ is listed in [the rounds](#the-rounds).

### The regeneration commands

- `(cd framework && python3 -m runner.docs)` writes the generated pages (`docs/reference/`, `CONTEXT.md`, `MAP.md`) from the schema, `base.toml`, `settings.toml` and the parser. Run it after a step that changes any of those, or a docstring or help text they read. It needs no CLI, so it outlives round 05's removal of `heimdall make`.
- `(cd framework && python3 -m runner.schema)` writes `framework/schema/run.schema.json` from `framework/schema/run.toml`. Run it after a step that changes `run.toml`, before `runner.docs`.
- A generated page is never edited by hand. `git status --short docs/ framework/schema/` after regenerating shows what to commit.

### The V id rule

A new decision note in a live doc's **Decisions** takes the next free V id, at the moment it is written: one more than the highest in `docs/`, given by `grep -rhoE "\bV[0-9]+\b" docs/ | tr -d V | sort -n | tail -1`. At `fc70439` that is V384. One round runs at a time, so two notes never take one id.

### A live-doc step's seam

A step that writes a live doc's last state is tested at `tests/runner/test_docs.py`, after `(cd framework && python3 -m runner.docs)`:
- `test_nothing_of_the_old_manual_is_left` (`:52`): the page has front matter;
- `test_frontmatter` (`:61`): it has an `id` and a one-line `summary`;
- `test_a_live_doc_affects_pages_that_exist` (`:126`): each `affects` id is a stable page;
- `test_the_map_lists_every_page_and_its_overlay` (`:153`): `docs/MAP.md` shows the overlay.

Its files are `docs/live/<slug>.md` and the regenerated `docs/MAP.md`. No stable page is edited.

## The work-dir rewrite (G5, G6): how every round does it

The last phase of any round that changes what a work dir's files may hold (01, 03, 04, 05, 06, 07, 08, 09, 10). Round 07's is a strictness report, since no key changes name.
1. **Dry run.** A script, `forge/rewrites/<round>/rewrite.py`, never in the package and never committed, reads each work dir. It writes `forge/rewrites/<round>/report.txt`, giving per work dir each file and its diff. It writes nothing in a work dir.
2. **If the report is empty:** the step closes with "nothing to rewrite" in the round's log.
3. **Otherwise ⏸:** the round stops and says where the report is. Your word in chat starts the next step.
4. **Backup, then write:** `tar czf forge/backups/<round>/workdir-<n>.tgz` of exactly the files the report names, then the write.
5. **Check:** `heimdall check` on every errand file of each work dir, and `heimdall status AE` on each AE that has Runs, are clean with the round's code.

**The script's modes:** `--dry-run` (step 1), the write (step 4, no flag), and `--verify`. It reads the work dirs `~/Himinbjorg/workdirs.toml` lists, in its order, or one work dir given as `--work DIR`. Before the dry run, it records each point's identity and each plot document's and recipe's tables in `before-<n>.json` beside the report. `--verify` reads each written file again with the round's code, from the work dir itself, and compares with that record. A difference fails the step and names the file and point.

**A rewrite step's files** are none in git:
- the script, `report.txt` and `before-<n>.json` under `$HEIMDALL/forge/rewrites/<round>/` (`forge/` is in `.gitignore`);
- the backups under `$HEIMDALL/forge/backups/<round>/`;
- after the word, exactly the work-dir files the report names.

**A rewrite step's seam:** the script runs first on a scratch copy of the fixture work dir.
1. `cp -a $HEIMDALL/tests/fixtures/work $HEIMDALL/forge/scratch/<round>/work`.
2. Into the copy go the old forms the step names, each in one file. A plot document is written the way `tests/runner/test_derived_axes.py`'s `a_document` (`:25`) writes one.
3. The script runs with `--work` naming the copy, `HEIMDALL_WORK` set to it, and `HEIMDALL_CONFIGS`, `HEIMDALL_RECORDS`, `HEIMDALL_RESULTS` and `HEIMDALL_REPORTS` unset, so every root is under it.
4. The dry run lists exactly the seeded files, the write rewrites them (no word: the copy is scratch), and `--verify` passes. Run again with no seed, the report is empty.

Only then is the script run on the work dirs. The step's log keeps the seam's report.

## The rounds

| Round | Holds (audit findings and issues) | Rewrite | ⏸ | Size | Blocked by | Folder |
|---|---|---|---|---|---|---|
| **01 queue_and_jobs** | 03 (all); 2.3, 2.5; 6.5; 7.1 (`jobqueue.py`); 7.2 (the socket query, N11); 7.4 (`offered`/`act_on`); 7.6 (`refuse_unreachable`); 8.1 (the JOB half), 8.5 | `queued-to` → `queued_to` | the rewrite | M | the order to build | [written](01_queue_and_jobs/00_Plan.md) |
| **02 live_view** | 04 (all); the developer's additions of 2026-11-23 (D1–D8: the late watcher's snapshot and grids, `[watch] columns`, one `run.jsonl` a run with its window and compaction, Ctrl-C leaves and `s` stops, `worker_every` 60) | none | none | M | 01 | [written](02_live_view/00_Plan.md) |
| **03 scorched_earth** | 6.1; 2.1 (stubs, `migrate`, `records`, `setup --project`); 2.7 (the startup probes); 7.3 (what is dead in practice); 8.1 and G4; 8.7 (the "is now" texts); I-20, I-25 (its 6.1 part), I-26 (moot: no table of retired names); N1, N2 | v2 → v3, `run` → `configuration`, records' `format`, recipes and statistics of formats 1 and 2 | the rewrite | L | 02 | [written](03_scorched_earth/00_Plan.md) |
| **04 stages** | 01 (all); 2.2; 6.4; 7.1 (`stages.py`, `measure.py`); 7.4 (`_draw_stage`, `cmd_plot`); G1, G2; I-46, I-70 (the stage selector); N5, N7 | `[errand] plot`/`stats`, `[plot] statistics`/`make_report` → `stages` | the rewrite | L | 03 | [written](04_stages/00_Plan.md) |
| **05 cli_shape** | 2.1 (`doctor`, `make`), 2.4, 2.6, 2.7 (the dispatch table), the command set; 7.4 (`_main`); 7.5; 7.6 (`--set`, `--plain`/`--json`); 8.1 (AE/AER metavars, G3), 8.2, 8.3; I-35, I-36 (N6), I-37, I-70 (`--keep`, `--plain`), I-71; N7 | `[heimdall.<cmd>]` option names | the rewrite | M | 04 | [done](05_cli_shape/00_Plan.md) (54b773c) |
| **06 v3_model** | 6.1 (`v3.py`, `schema/v3.toml`, `run.v3.schema.json`); 8.7; 8.8 (`event_count`); I-21, I-91 | `#:schema` lines | the rewrite | L | 05 | [done](06_v3_model/00_Plan.md) (fb57b73) |
| **07 schema_walk** | 6.2; 6.6 (figure classes as data); 7.2 (`figures`); 7.4 (`check_plot`); I-42, I-161 | a strictness report | the report | M | 06 | [built](07_schema_walk/00_Plan.md) (5a897af) |
| **08 mpl_backend** | 5.1, 5.2, 5.3 (every row but secondary axes), 5.4; 6.6 (colours to `palettes.toml`); I-47, I-48 (its heat-map line), I-162; N8 (with alpha), N9 | colours and markers (N8) | the developer's eye (P1.5, amended 2026-11-23); the rewrite | L | 07 | [written](08_mpl_backend/00_Plan.md) |
| **09 plot_regroup** | 6.3; 8.8 (the spelling rule); Q6.3; N3 | `[plot]` keys to their objects | the tree (P1.1, N3); the rewrite | M | 08 | [written](09_plot_regroup/00_Plan.md) |
| **10 vocabulary** | 8.4, 8.6; I-153; the glossary lines no other round wrote; N3 | the keys its word table moves | the table (P1.1, N3); the rewrite | S | 09 | [written](10_vocabulary/00_Plan.md) |
| **11 code_health** | 7.1 (the files still over 800 lines), 7.2 (`base_style`, `house_style`, `_options`), 7.3 (the sweep again); I-50 as far as it reaches; I-42 (`_pages`, `load_across`); I-21 (`config.parse` split); N10, N11 | none | none | L | 10 | [written](11_code_health/00_Plan.md) |

One round runs at a time (`work.md`). Each round's review (stage 4) is by another session, and the close (stage 5) follows each round's review. A round folder is deleted at its close, so no round links into another round's folder. A round names another's steps in words ("round 08's P4.3").

## What each round settles at pickup

These are drafted in the plans and settled by a named step, against the code as it then stands:
- **Every round:** its files' current lines (How a step is done, 1).
- **04:** the stage contract (`Outcome`, `Context`, `run_stages`) is designed in its plan's "The design: the stage contract". Its P1 builds it.
- **06:** the name table is in its plan. P1 inventories every use at pickup, and the identity golden file is the check at every commit.
- **08:** amended 2026-11-23: mkhtml's look is the default, read from YODA's `default.mplstyle` at pickup (P1.3); Paint draws it (P1.4); today's Paint look is the preset `heimdall:root` (P1.5). The palettes and their scores are in its plan (P4).
- **09:** the `[plot]` tree is drafted in its plan. P1.1 checks it against round 08's final `base.toml`, then ⏸ (N3).
- **10:** the word table is drafted in its plan. P1.1 settles it against the code, then ⏸ (N3). A word whose change would move a key does not go into the round: it goes to `Postponed.md`.
- **11:** P1.1 redraws the job maps by its plan's cut rule.

## Coverage: the prompt, the audit, the rounds

Each item of `.plans/Prompt.md`, the audit's findings that read it, and the rounds that build them:

| The prompt's item | Audit | Rounds |
|---|---|---|
| Run, plot, stats and report independent, but coordinated | 01 (1.1–1.5); 2.2; 6.4 | 04 |
| Values derived again, better cached | 7.2 | 01 (the socket query), 07 (`figures`), 11 (styles, `_options`) |
| Logic as data; hard-coded values; boilerplate | 6.6; 7.4; 7.6 | 01, 04, 05, 07 (figure classes), 08 (colours) |
| A file holding too much | 7.1 | 01 (`jobqueue.py`), 04 (`stages.py`, `measure.py`), 05 (`session.py`, `request.py`), 11 (the rest) |
| Dead code | 7.3; 6.1; 2.1 | 03, 06, 11 (the sweep again) |
| Progress tracking | 04 (4.2–4.4) | 02 |
| Long conditional chains | 7.4 | 01, 04, 05, 07 |
| The CLI: obvious, few commands, `plot` on an AER with a TOML for the look, `runs`-like actions | 02 (2.1–2.7, the command set); 03 (3.7); 8.1–8.3 | 01, 03, 04, 05 |
| Decommissioning commands | 2.1; 2.6; the command set | 03 (stubs, `migrate`, `records`, `score`, `deck`), 05 (`doctor`, `make`; `test_the_command_set`) |
| TOML keys: headers, nesting | 6.3; 6.4; 6.5; 8.8 | 01 (`queued_to`), 04 (`stages`), 09 (`[plot]` by object) |
| Schema vetting; no legacy; scorched earth | 6.1; 6.2 | 03, 06, 07 |
| Vocabulary | 08 (8.1–8.8); 3.5; 3.7 | 01, 03, 05, 06, 09, 10 |
| Palettes | 5.4 | 08 (P4) |
| `--priority` and `prioritise` | 3.2; 3.3 | 01 (P2) |
| mpl and root alike: both support a key, or neither | 5.2 | 08 (P2), N8, N9 |
| matplotlib's features: dpi, size, background, aspect, ticks, scales, secondary axes, label positions, grids, fonts | 5.1; 5.3 | 08 (P1–P3); secondary axes → 08's `Postponed.md` (Q5.3) |
| The queue's place on the machine line | 3.4 | 01 (P5.1) |
| `watch` with too many points | 4.1 | 02 (P1) |
| `watch` on an existing run: grids of what ended; the run's log, its window and compaction; the watch and log defaults (the developer, 2026-11-23) | none | 02 (P4–P7) |

## Always / Never (every round)

- **Always:**
  - one concern a commit, staged by path;
  - the live doc in the same commit as the behaviour;
  - a test that fails on the old code first;
  - `taskset -c 0-5 nice -n 10` for every suite and build;
  - the fast suite (`python -m pytest -q -m "not slow"`, stack loaded) green at each phase's end.
- **Never:**
  - push;
  - rebuild `App_Pythia`, `App_yd2rt`, a module program or a Rivet plugin, or run a build that can (`heimdall build --framework` with no target, `--tests`, `make test`);
  - change what an identity or a seed hashes;
  - touch `tests/reference/`, but for N1's deletion in round 03;
  - write into a work dir outside the rewrite's step 4;
  - name a work dir or a study in a committed file;
  - keep an old name readable "for a while" (scorched earth).

## The ledger: every audit finding, homed

Each finding of the audit, at the level of its parts, with the round and steps that close it. Each round's own ledger gives the same rows from its side.

| Finding | Round: steps |
|---|---|
| **01 Stages** | |
| 1.1 the stages call each other | 04: P1.1, P2.1, P2.2 |
| 1.2 measuring and drawing share a Paint pass | 04: P2.1 (the cost measured) |
| 1.3 `run_one`'s hand-coded stops | 04: P1.2 |
| 1.4 ten switches in three places | 04: P3.1, P3.2 |
| 1.5 compare figures and sheets inside each drawing | 04: P5.2 |
| **02 Commands** | |
| 2.1 the stubs, `migrate`, `records`, `setup --project` | 03: P5.1–P5.3 |
| 2.1 `doctor`, `make` | 05: P4.1, P4.2 |
| 2.2 `plot`'s target by flag | 04: P4.1, P4.2 |
| 2.3 a job's life in three commands | 01: P4.1, P4.2 |
| 2.4 one verb, many spellings | 05: P2.1, P2.2; 03: P5.1 (`migrate --apply`, `--list`) |
| 2.5 the run reference's help twelve times | 01: P4.1 |
| 2.6 the machine commands overlap | 05: P4.1, P4.2 (`image` kept: Q2.1) |
| 2.7 the start-up probes | 03: P4.2 |
| 2.7 `_main`'s 42 branches | 05: P5.3 |
| the command set it proposes (30, and two aliases) | 05: P5.3 (`test_the_command_set`); 10: P2.2 (`tag`, if renamed) |
| **03 Queue** | |
| 3.1 the fork | 01: P1.2 |
| 3.2 `--priority` | 01: P2.1 |
| 3.3 `prioritise` | 01: P2.2 |
| 3.4 the place on the first line | 01: P5.1 |
| 3.5 the words | 01: P5.2 |
| 3.6 `stop` on a queued job | 01: P3.1, P3.2 |
| 3.7 a verb per effect | 01: P3.1–P3.3 |
| **04 Watch** | |
| 4.1 the view overflows | 02: P1.1, P1.2 |
| 4.2 the statistics count | 02: P2.1 |
| 4.3 other uncounted steps | 02: P2.2; `setup --example` → 02's `Postponed.md` |
| 4.4 plain against live | 02: P3.1 (and P3.2 if P3.1's test fails) |
| **05 Backends** | |
| 5.1 mpl from the page document and `base.toml` | 08: P1.1–P1.3 |
| 5.1 mkhtml's look the default; `heimdall:root`; the developer's eye | 08: P1.3–P1.5 ⏸ |
| 5.2 every key read by both | 08: P2.1 |
| 5.2 bands, corner titles, `best`, heat maps | 08: P2.2–P2.4 |
| 5.2 one colour grammar, markers by name (N8) | 08: P2.5 |
| 5.2 alpha in a colour (N8, as answered) | 08: P2.6 |
| 5.3 dpi, size, ratio heights, label positions, fonts | 08: P1.2, P1.3, P2.1 |
| 5.3 background, aspect | 08: P3.1 |
| 5.3 ticks, grids | 08: P3.2 |
| 5.3 symlog, logit | 08: P3.3 (N9) |
| 5.3 secondary axes | 08's `Postponed.md` (Q5.3) |
| 5.4 palettes | 08: P4.1, P4.2 |
| **06 Config** | |
| 6.1 the v2 dialect, `[file] schema` | 03: P2.1, P2.2 |
| 6.1 the rename tables, `LENIENT`, `strict=False` | 03: P3.1 |
| 6.1 `OLD_PLACEHOLDERS`, `REPLACED`; `metrics.ALIASES`, old table formats | 03: P3.2, P3.3 |
| 6.1 `FIGURE_TABLES`, `RETIRED_BACKENDS`, `refuse_old_source`, `paths.RETIRED`, `check_retired`, `tools.EXPORT`, `{repo}`, `formerly` | 03: P4.1 |
| 6.1 the old layouts probed on every command | 03: P4.2 |
| 6.1 the rewriters and retired commands | 03: P5.1–P5.3 |
| 6.1 the contradiction with `code.md` | 03: P6.1 |
| 6.1 the cost to old Runs | 03: P1 (the rewrite) |
| 6.1 `v3.py`, `schema/v3.toml`, `run.v3.schema.json` | 06: P3.4, P4.1, P4.2 |
| 6.2 one walk from the root | 07: P1.1–P1.3 |
| 6.2 the class rules as schema data | 07: P2.1, P2.2 |
| 6.3 one tree by object | 09: P1.1, P2.1–P2.4 |
| 6.4 statistics in four places | 04: P3.1, P3.3 |
| 6.5 one `[heimdall]` spelling | 01: P5.3 |
| 6.6 the figure classes and `FIGURE_PLANS` | 07: P2.1, P2.3 |
| 6.6 the colours | 08: P4.3 |
| 6.6 the rename tables | 03: P3.1; 06: P3.4 (deleted) |
| 6.6 the timings | closed: left as constants (the audit's own word) |
| **07 Health** | |
| 7.1 `queue.py` | 01: P1.1 (`jobqueue.py`) |
| 7.1 `stage/…` | 04: P1.1, P2.1 (`stages.py`, `measure.py`) |
| 7.1 the session out of `cli.py` | 05: P5.1, P5.2 |
| 7.1 the rest; the one-job check; the ranks | 11: P1.1, P1.2, P2.1–P2.6 |
| 7.2 `base_style`, `house_style` | 11: P3.1 |
| 7.2 `figures(errand)` | 07: P3.1 |
| 7.2 `cli._options()` | 11: P3.1 (N11) |
| 7.2 `stop -i`'s double socket query | 01: P4.1 (N11) |
| 7.2 the bar graphs, the imports (I-167, I-168) | closed here: the audit names them as overlaps, and they stay in `Issues.md` (11's `Postponed.md`) |
| 7.3 what is dead in practice | 03: P6.2 |
| 7.3 the sweep again | 11: P4.1 |
| 7.4 `_main` | 05: P5.3 |
| 7.4 `check_plot` | 07: P2.2 |
| 7.4 `_draw_stage` | 04: P2.1 |
| 7.4 `cmd_plot`'s refusals | 04: P4.1 |
| 7.4 `offered`, `act_on` | 01: P3.3 |
| 7.5 `getattr(args, …)`, forged `Namespace`s | 05: P5.1, P5.3 |
| 7.6 the run reference's help | 01: P4.1 |
| 7.6 `--set` seven times | 05: P1.1 |
| 7.6 `--plain`, `--json` per command | 05: P1.3, P5.4 |
| 7.6 `refuse_unreachable` | 01: P4.3 |
| **08 Vocabulary** | |
| 8.1 JOB | 01: P4.1 |
| 8.1 `[errand] run` | 03: P2.3 |
| 8.1 AE and AER | 05: P3.1 |
| 8.2 `--set`'s two meanings | 05: P1.1, P1.2 |
| 8.3 `--points`' three meanings | 05: P3.2 |
| 8.4 statistics, metric, measure, rank | 10: P1.1, P2.1 |
| 8.5 the queue's words | 01: P5.2 |
| 8.6 tag, label, name, title | 10: P1.1, P2.1, P2.2 |
| 8.7 v2's words in messages | 03: P3.1; 06: P2, P3, P5 |
| 8.8 `queued-to` | 01: P5.3 |
| 8.8 `event_count` | 06: P2.2 |
| 8.8 one spelling rule | 09: P3.1 |

## The issues the rounds close or carry

| Issue | Round: steps |
|---|---|
| I-20, I-26 | 03: moot (no table of retired names) |
| I-21 | 03: P1 (old Runs); 06: P2–P5; 11: P2.2 (`config.parse` split) |
| I-25 | 03: its 6.1 part; the rest → 03's `Postponed.md` |
| I-28 | 03's `Postponed.md` |
| I-35 | 05: P5.1, P5.2 |
| I-36 | 05: superseded (N6) |
| I-37 | 05: P5.4 |
| I-42 | 07: P2.1, P2.2, P3.1, P3.2; 11: P2.3, P2.4 |
| I-46 | 04: P5.2 |
| I-47 | 08: P2.2 |
| I-48 | 08: P2.4 (its heat-map line; the rest stays) |
| I-50 | 11: P1.2, P2.5; the package moves → 11's `Postponed.md` |
| I-70 | 04: P3.2; 05: P1.3 |
| I-71 | 05: P4.1, P4.2, P5.3 (`image → stack image` declined by Q2.1) |
| I-91 | 06: P6.1 |
| I-153 | 10: P1.1, P2.1, P2.2 |
| I-161 | 07: P1.2 |
| I-162 | 08: P2.2, P2.3 |
| I-167, I-168 | stay in `Issues.md` (11's `Postponed.md`) |

## Progress

| Round | Status |
|---|---|
| 01–11 | built, 2026-11-23 to 2026-11-29 (each round's Progress table). Each waits for its review by another session (stage 4), then its close. Held for the developer: round 04's P6.1 write, round 08's 42 plot documents written by `--plan`, and round 11's `plot_style.chosen` contradiction (11's Implementation_Notes) |
