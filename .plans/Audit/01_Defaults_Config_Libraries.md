# 01 · Defaults, config and libraries

Source: `Prompt.md` item 1. Stage 1 (source), expanded for a design plan. No code changed.
Read: `settings-errand`, `settings-report`, `reports`, `plots-statistics`, `outputs`, `identity`, `errand-file`, `live-adopted-runs`, `live-grand-ranking`. Code checked only where a claim carries the design; each such claim has its `file:line`.

Four separate changes. They share no code and should be four rounds, not one.

---

## 1a · The built-in default for report and stats becomes empty

**Asked.** No options set means no options. The working default (options and layout) moves into a TOML file, in Heimdall or in Himinbjorg. Configs opt in explicitly.

**Holds today.**
- **Report.** The default is code: `report.HEADLINE` (`report.py:53`), `default_sections` (`:319`), `default_recipe` (`:328`). A folder with no `report.toml`, a config with no `[report]`, and several sources on the command line all get it. The look's defaults (`font`, `size` 9.5, `accent`, `columns` 2, `contents`, `method`, `context`) are in `framework/schema/report.toml`.
- **Stats.** Three things act as a default: the metrics computed and scored (the registry's `default=True` and `shown=True` flags, eleven and one), the `[ranking]` defaults in the schema (`cost`, `over_pages`, `gates`, `trim`), and the summary's section order (`bars.summary_model`).
- **A mechanism exists for opting in.** `[report].template` names a recipe laid under the table, "named as `[file].import` names a file". `[file].import` with `only = [...]` takes chosen tables from another file.

**Found.**
1. *"Empty" has two readings, and they differ in cost.* (a) With no `[stats]` and no `[ranking]`, nothing is measured and no summary is written. (b) The numbers are measured as today, and only the summary's layout and the report are empty. Reading (a) changes what `statistics.csv` holds for every config that says nothing. Decision Q1.1.
2. *The flip is silent for every existing config.* After it, a config that never wrote `[report]` or `[ranking]` gets nothing, with no word. The repo's own rule for such a change is a refusal naming the way on, and `heimdall migrate` writing the line (as for `[score]`, V282). Decision Q1.3.
3. *Several sources on the command line have no config to opt in.* `heimdall report <A>/<E>` today builds "the default over several". It needs a spelling: the preset named as the recipe (`heimdall report heimdall:default.toml <A>/<E>`), since "a recipe is always named with its `.toml`".
4. *The default metric list would have two owners.* The registry's `default` flag and the preset would both say it. One must go: the preset lists the metrics, and the flag leaves the registry. Thresholds stay in the registry: they define a metric, they are not an option.
5. *An older Run's documents.* A Run's `plot.toml` keeps the `[stats]` it was written with, and its `report.toml` is rewritten from the config each job. A document written before the change, with no `[ranking]`, must still rank as it did. So a document needs to say which rule it was written under. `plot.toml` gets a `format` key from `heimdall records upgrade` already.
6. `report.HEADLINE` is held to `stats.metrics.CATEGORIES` by a test. The preset needs the same test.

**Where the file lives: Heimdall.** Recommended, for four reasons.
- Himinbjorg holds what a machine built (V122). A default is authored.
- It must be the same on every machine, or one Run draws two reports. A file in Himinbjorg can differ per machine and is not versioned with the code that reads it.
- The invariants forbid rewriting Himinbjorg's live state, so every change to the default would need a migration there.
- In the checkout the suite tests it, and the generated reference can render it.

Path: `framework/presets/default.toml`, holding `[stats]`, `[ranking]` and `[report]` with its sections. A machine or a study that wants its own writes its own file and names it. No implicit layering (Himinbjorg under work dir, as `style.toml` has): implicit layers are what this item removes.

**How a config opts in.** Options:

| | Form | For | Against |
|---|---|---|---|
| A | `[file] import = ["heimdall:default"]`, with `only` to pick tables | one line; reuses import's merge, `drop`, and the record's snapshot | imports name files in `configs/` today: needs a `heimdall:` prefix in `config_file` |
| B | a key per table: `[stats] preset = "default"`, `[report] template = "heimdall:default"` | each table says its own | three lines; a new key in two tables |
| C | `[errand] defaults = "default"` | shortest | a third mechanism beside import and template |

Recommended: **A**, and `[report].template` takes the same `heimdall:` prefix, so a recipe file that is not an errand file can use it too. One resolver changes.

**Unverified, to probe in the round:** whether `[file].import` accepts a file holding no `[errand]` and no `[cfgs]` (a preset is only `[stats]`, `[ranking]`, `[report]`).

**Done when.** A config with no opt-in line gets no report sections and (per Q1.1) no summary, and the command says so in one line with the line to add. The fixture configs opt in and their outputs are unchanged, byte for byte. A Run written before the change draws and ranks as before. `heimdall migrate` adds the line. The preset's categories are held to the registry by a test.

---

## 1b · `library` defaults to true

**Holds today.** `[errand.library]` defaults to `false` (`framework/schema/run.toml:168`). With `true`, a generation point is keyed, run into `records/<A>/library/<key16>/`, and linked from the Run. It is in no identity and no seed, so the flip reruns nothing by itself.

**Found.**
1. **Every Run not yet adopted would be refused.** Confirmed by reading. With the setting on, every point's plan becomes a library point (`cli.py:509`), and at the run's start each is linked (`cli.py:1544`). `library.link_into` refuses a point whose folder is the Run's own and holds anything: "is a folder of this Run's own, and the point is to be pooled" (`library.py:95-99`). So after the flip, `heimdall run` on any existing Run stops until `heimdall library adopt` is run on it, which writes into a work dir (ask first). Severity: high. Decision Q1.4.
2. **A copied Run folder stops drawing.** `plots.md` promises a Run's folder "can be copied anywhere and drawn there". A library point is a relative link, `../../../library/<key16>`. A copy of the Run's folder alone has dangling links. With the default on, this holds for every new Run. Needs either `cp -L` said in the guide, or an export command. Severity: medium.
3. **`--rerun` reaches further.** It reruns a library point in its entry, for every Run that links it. Harmless as an opt-in; as the default, a `--rerun` in one errand replaces points other errands show. It says which, but only after the fact.
4. **Locks on a cluster are unproven.** The entry's lock is `flock`. I-87 says it may not hold on Lustre's `localflock` or old NFS. `heimdall cluster` with the default on puts every array task through that lock.
5. **Open on the same subject:** I-130 (where an `"only"` Run's log lives), I-135 (three fixtures' keys hold an absolute cache path, so they never pool across checkouts), I-146.
6. The fixtures and most tests assume a point's folder is a folder. The default's flip moves many expectations; the alternative is a fixture `heimdall.toml` that says `library = false`.

**Options for existing Runs (Q1.4).**
- **A (recommended): a point with a folder of its own stays the Run's own.** The mirror of V263 (a link makes a point a library point): a non-empty own folder makes it not one. New points pool, old Runs run as before, nothing is rewritten, and `adopt` joins them when the developer chooses.
- B: refuse as today, naming `adopt`. Every old Run needs a write into a work dir first.
- C: adopt automatically at the run's start. A silent rewrite of records.

**Done when.** A new errand pools with no key written. An existing Run with its own folders runs and draws as before, with no refusal and no file moved. `heimdall cluster` either pools safely or says it does not. The guide says how to copy a Run that links.

---

## 1c · `errand.name` may be empty

**Asked.** `[errand].name` may be left out when the selected configuration gives `<cfgs>.errand = <name>`. With neither, a clear error.

**Holds today.** `errand.name` is required (`keys.md`). A configuration already has the key, under another name: `cfgs.<name>.name`, "the errand folder above this configuration's Run" (`settings-errand`). There is no `cfgs.<name>.errand`.

**Found.**
1. *The prompt's key does not exist under that name.* Either `cfgs.<x>.name` is meant, or a rename to `errand` is wanted. A rename is an alias, a refusal and `migrate`. Decision Q1.5.
2. *Commands that have no selected configuration need a name too.* `heimdall ls`, `status` with no argument, `check` (plans every configuration), `plot <A>/<E> --across`, `rank <A>/<E>`, compare figures (`<E>/compare/<name>/`), `report <A>/<E>`. Rule proposed: a per-configuration command resolves the name per configuration, and `check` reports each configuration that has none. An errand-level output (across, compare) needs `[errand].name`, and is refused naming it.
3. *An importing file* "always names its own errand" today. The same relaxation applies.
4. Not asked, and rejected by the prompt's wording: falling back to the file's stem. Listed as an assumption.

**Done when.** A file with no `[errand].name` whose configuration names its errand plans and runs into that folder. With neither, the error names both keys and the configuration. `heimdall check` names every configuration without one.

---

## 1d · Library merging

**Asked.** (a) Merge the libraries of two assignments. (b) Import, by copying, any library and merge it into the current one. Conflicts (same key, other value) are defined and reported, and nothing is overwritten unsaid.

**Holds today.** A library is per Assignment: `records/<A>/library/<key16>/`, `results/<A>/library/<key16>/`, and the index `points.jsonl`. Links are relative within the Assignment. The key is a sha256 of the point's identity parts. `adopt` already handles a duplicate (`<name>.adopted-duplicate`), and `prune --duplicates` keeps one drawn with another seed (`library._independent`).

**Found.**
1. **Across machines, almost nothing would pool.** The key hashes each tool's `exe` sha256. Two builds of `App_Pythia` give two keys for one physics. An imported library from another machine is then complete, valid, and never hit. The command must say this, not promise pooling. Useful cases: two work dirs on one machine, and two Assignments of one work dir.
2. **Whether two Assignments ever share a key is not known.** If a part holds an Assignment's own path (`{work}/configs/<A>/…` in an `argv`), the same card in two Assignments gives two keys, and (a) merges nothing. This is an observable fact: probe it (plan one point in two Assignments, compare `library.parts`) before designing (a).
3. **"Same key, other value" needs a definition,** since the key is the content's hash. What can differ under one key:

| Case | Rule proposed |
|---|---|
| same seed, same product bytes | identical: skipped, counted |
| the target's entry unfinished, the incoming complete | the incoming fills it, under the entry's lock, and is listed |
| both complete, another seed (a `random` seed is not in the key) | independent events: the target's kept; the incoming set beside it only with `--keep-duplicates`; listed with both seeds |
| both complete, same seed, other product bytes | a real conflict: the target's kept, listed first, exit 1 |
| the incoming unfinished, or failing `library verify` | not taken, listed |
| the incoming of another record format | not taken, listed |

4. **Two shapes for (a).** A copy into one Assignment's library (both keep their own), or one library above the Assignments (`records/library/`), which makes (a) unnecessary and moves every link. The second is I-146's idea and a layout migration of every work dir. Decision Q1.6.
5. The index records who made an entry (`first_run`). An imported line should say where it came from (`kind = "imported"`, the source's path), or `library list` names Runs that do not exist here.
6. `prune` and `adopt` refuse while a job of the work dir runs. So must these.

**Proposed commands** (dry run unless `--yes`, as `prune` and `adopt`):
```
heimdall library merge <A-from> --into <A>           # (a)
heimdall library import <work dir>[:<A>] --into <A>  # (b): the dry run says how many entries and how many bytes
```

**Done when.** A dry run lists every entry as new, identical, filled, independent or conflicting. `--yes` copies only the new and the filling. No existing file changes without a line naming it. `library verify` is clean afterwards. A conflict of the fourth kind exits 1.

---

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q1.1 | Does "empty" stop the numbers being measured, or only the summary and report? | Only the layout: `statistics.csv` keeps its base columns and the metrics the config names; with none named, no summary |
| Q1.2 | The preset lives in Heimdall (`framework/presets/default.toml`), opted into by `[file] import = ["heimdall:default"]`? | Yes |
| Q1.3 | A config with no opt-in: refused with the line to add, and `migrate` writes it? | Yes, a refusal for `heimdall report`; one note a command for stats |
| Q1.4 | With `library = true` the default, an existing Run's own point folders stay its own (option A)? | Yes |
| Q1.5 | The configuration's key keeps its name `cfgs.<x>.name`, with no new `errand` key? | Yes |
| Q1.6 | Merge by copying into one Assignment's library, leaving the layout as it is? | Yes; a work-dir library stays I-146 |
| Q1.7 | On a conflict the target's entry always stays, and the command exits 1? | Yes |

**Answered (2026-11-13).**
- **Q1.1: stricter than recommended.** With no stats options, a drawing measures nothing and only redraws the pages. Existing statistics files stay as they are. So:
  - the draw step must stop clearing `statistics/<set>/` when it measures nothing (the same change 2b needs);
  - a page's `legend_metric` and a `metric` figure need numbers: with none measured they read the table on disk, or are left out and said;
  - 1a's "Done when" reads: a config with no opt-in gets no `statistics.csv` written, no summary and no report sections, and its older statistics files are byte for byte what they were.
- The developer's reason ("recomputing again and again won't change anything") is also a policy for configs that do opt in: measuring is skipped when nothing that feeds the numbers changed. That, and the idea of one store per Run, are in [06](06_Stats_Efficiency.md).
- **Q1.4: as recommended.** A point with a non-empty folder of its own stays the Run's own.
- **Q1.2 and Q1.3: changed, and 1a with them.** The preset is in Heimdall (`framework/presets/default.toml`) and is **laid under every config by default**. A config turns it off; it does not opt in. This reverses the prompt's "configs opt into it explicitly", on the developer's later word.
  ```toml
  [file]
  # left out: presets = ["heimdall:default"]
  presets = false          # no options means no options (then Q1.1 holds: nothing is measured)
  presets = ["./mine"]     # another preset in its place
  ```
  - The switch is `[file] presets`, not `[heimdall] import_presets` as first named: `[heimdall]` holds only options of commands, and `[file]` is how a file is read.
  - The config's own tables win, key by key, as for an import. `[file] drop` takes out a key the preset gave.
  - What this removes: finding 2 (the silent flip) and finding 3 (several sources with no config) no longer apply, and no `migrate` is needed. Q1.3 is moot.
  - What is left of "the built-in default becomes empty": the code holds no default; the file holds it. Findings 4 (the metric list's one owner), 5 and 6 stand.
  - A record's snapshot keeps the files a run read, its imports among them. The preset must be one of them, so a Run draws with the preset it ran with after Heimdall's changes.
  - **Done when**, in place of 1a's: the fixture configs, unedited, give the same outputs byte for byte; a config with `presets = false` and no stats tables measures nothing and leaves older statistics files alone; a config's own key wins over the preset's and `--show-config` names the preset as the source of the rest.
- **Q1.5, Q1.6, Q1.7: as recommended.** `cfgs.<x>.name` keeps its name. Merging copies into one Assignment's library. On a conflict the target's entry stays, and the command exits 1.

**Assumptions.** No fallback to the file's stem for the errand's name. Thresholds stay in the registry. No implicit preset layers. `heimdall cluster` is in scope of 1b only as "say what it does".

**Order.** 1c is small and alone. 1a needs Q1.1 first and touches every fixture. 1b waits on Q1.4. 1d waits on its probe. Overlaps: I-130, I-135, I-146, I-87, I-26.
