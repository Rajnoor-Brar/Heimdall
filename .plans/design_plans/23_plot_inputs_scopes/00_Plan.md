# 23 Plot inputs, the chain's scopes, plotting's off switch

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's requests in conversation on 2026-12-07:
- "heimdall u-res fPlot <file name> -o <outputdir> for one off plots, perhaps this support folders with plot.toml as well";
- how plot decides which file it takes, and "how do we expand or make this better";
- "should we decommission post as well, and have user have it to be normal tool in chain? and make plot be standard opt-in tool".

Status: **approved 2026-12-07.** Gate 1 answered the same day: every item as recommended but items 9 and 10. Plot and stats stay on by default, and how to turn them off is documented (the developer: "Keep plot and stats on by default, (make sure its documented how users can turn them off) Otherwise I accept all").

## What it makes

1. **Every YODA a point writes is drawn**, not only the first one. A configuration may name which outputs to draw.
2. **`pre` and `post` written inside the chain**, as its first and last entries, instead of as separate keys. They run and hash exactly as today.
3. **Plotting stays on by default, and its off switch is documented** in one place a user finds: the stages to leave out, per errand, per configuration or per job.
4. **One-off plots:** `heimdall plot <folder> -o DIR`, and ROOT files named in a `plot.toml`.

## Context, read from the code at `276d1b0`

**How plot picks a point's file:**
- `plot_data.yoda_of` (`framework/runner/plot_data.py:248-254`) returns the first interface that is a product, not a copy, with suffix exactly `.yoda`. The second and later YODA products are never drawn and never said. A `.yoda.gz` product is never drawn.
- `Member.yoda` holds one path (`plot_data.py:144-155`).
- `plotdoc._member` writes it into the plot document as `yoda` (`plotdoc.py:347-371`), and `plotdoc.py:771-807` reads it back, for points and shards alike.
- Everything downstream is keyed by one path per point name:
  - `point_yodas` (`plot_data.py:268-297`);
  - `plot_pages._pages` and `raws_of` (`plot_pages.py:83`, `362`);
  - the measures (`measure.py:206`, `364`);
  - the merged and scanned figures (`plot_pages.py:127-295`).
- `point_yodas` already builds a per-point file when the errand has derived figures (`plots/derived/<point>.yoda`, cached by a stamp, `_cached`). That is the seam P1 uses: one assembled file per point, with nothing downstream changing.
- Reference data is looked up as `{analysis}.yoda` or `.yoda.gz` (`plot_data.py:100`).
- `u-res overlay` takes `.yoda`, `.yoda.gz` and `.root`. It converts ROOT with uproot into an overlay-owned YODA (`framework/runner/overlay.py`). `heimdall plot` takes no ROOT and has no `-o` (`cli_parse`).

**pre and post today:**
- `[errand]`/`[cfgs.<name>]` `pre` and `post` are lists in the chain's form (`schema/run.toml:283-295`, `467-477`), parsed by the same `config_chain._groups` as `chain` (`config.py:487-489`).
- `post.plan_pre` plans the pre stage as a point named `pre`, index -1, in `<cfg>/pre/` (`post.py:108-115`). Its products are inputs a point may name (`tools.py:288-294`), and its identity is part of every point's (`tools.py:237-238`). A failed pre stops the Run (`stages.py:102-110`).
- `post.plan` plans the post stage as a point named `post` (`post.py:127-137`):
  - an `input` naming a point product reads that product of every point (a `points` interface, `tools.py:296-300`; `{inputs}`, `tools_argv.py:291`);
  - `{points}` is the manifest;
  - its identity's `upstream` holds every point's identity;
  - it runs only when every point is complete (`post.py:140-149`).
- Both are planned by `_plan_stage` (`post.py:38-49`) from a copy of the configuration with `chain=groups`. A point named `pre` or `post` is refused (`post.py:102-105`).
- On Slurm, pre is the pre job (`--stages pre`), and post runs in the finish job, whose stages follow the configuration's (`cluster.py:173-179`).
- `config._check_used` reads `@q` selectors in `chain`, `pre` and `post` alike (`config.py:174`).

**Plotting as a stage:**
- `STAGES = ("pre", "points", "combine", "post", "stats", "plot", "report")` (`stages.py:26`). The default `stages` is every stage but `report` (`schema/run.toml:184-196`).
- A run without the plot stage still writes its plot document, and says `plot: not drawn (no plot stage): heimdall plot <A>/<E>/<R> draws it` (`docs/stable/internals/stages.md`, `stages.py:266-275`).
- The cluster's finish job follows the configuration's stages (`cluster.finish_stages`), so a changed default reaches Slurm with no code of its own.

**Corrections to what I said in conversation:**
- **`combine` is no longer a stage that runs `rivet-merge -e` into `<cfg>/<group>/`.** Round 46 (design 22, V573/V574) made it a table of modes merged by each producer's `[shard]` handler, a `merger` tool folder. The merged point is the point. `post.plan_combined` stays only for old Runs (`stages.py:127-145`, `docs/live/shards.md`). So my proposal to make "combine a real tool" is already built, and this plan leaves combine alone.
- **A merged point already has a "runs once" part:** its chain is its merges, then the groups that run once on the merged products. That is per merged point, not across points, so it does not replace `post`.

## The design

### Plot inputs (P1)

- **A point's drawn file is all of its YODA products,** assembled into one file per point: `plots/inputs/<point>.yoda`, cached by a stamp of its sources, as `derived/` is. When a point has exactly one YODA product and no derived figures, its own file is read, as today, with no copy.
  - Downstream code (pages, measures, merged and scanned figures, shards) keeps reading one path per point.
  - Derived figures are built on top of the assembled file.
- **Objects keep their own paths.** Rivet names an object by its analysis (`/ZEUS_2012_I1116258/d01-x01-y01`, `/ANA:OPT=x/…`), so two Rivets with different analyses never collide.
  - The same path in two of a point's files is refused, naming both files and the object (gate item 2).
  - `/RAW/` and `/_XSEC`-type objects come from the first file; the rest are checked like any other path. To verify at P0: what the assembled file's `/_XSEC` and `/_EVTCOUNT` should be when two Rivets read the same events.
- **`plot_from`** on `[cfgs.<name>]`, inherited from `[errand]`: a list of output names (`["jets.yoda", "dis.yoda"]`) to draw, in that order. Left out: every YODA product in the chain's order. Naming an output that is not a YODA product of the chain is refused at plan time.
- **`.yoda.gz` products** are drawn as well, decompressed into the assembled file.
- **The plot document** writes `yodas = [...]` per member. A document with the old `yoda = "..."` is still read as a one-item list, so no existing Run is redrawn for the format alone.
- **The drawing stamps** hold the list of sources and their hashes. A point whose sources are unchanged is not redrawn.
- **Post products** (a post `merged.yoda`, a fit's YODA) are not drawn by this plan (gate item 5).

### The chain's scopes (P2)

`before` and `after` entries in the chain, each holding groups in the chain's own form:

```toml
[cfgs.study]
chain = [
  { before = ["fetch"] },          # today's pre: once, before every point
  ["pythia", "rivet"],             # each point, as now
  "yd2rt",
  { after = ["merge", "fit"] },    # today's post: once, after every point
]
```

- **Parsing only.** `config_chain` splits them into `configuration.pre` and `configuration.post`, so planning, identity, running, records, folders (`<cfg>/pre/`, `<cfg>/post/`), stages and the cluster's jobs are unchanged.
  - Every existing pre and post stage keeps its identity: the golden identity file must not move.
  - P2's check proves it on the post fixture.
- **Position:** `before` only as the chain's first entry and `after` only as its last, at most one of each. Anywhere else is refused: "a `before` entry is the chain's first entry: it runs once, before every point".
- **`@q` selectors** work inside them as in `pre`/`post` today.
- **The old keys:** `pre` and `post` are read as the new form until the retirement date (gate item 7), and said once a process (`errors.say_retired`).
  - A configuration with both `pre` and a `before` entry is refused.
  - An `[errand]`'s `pre`/`post` (inherited by every configuration) has no chain of its own to live in, so its new spelling is gate item 8.
- **The stage names stay `pre` and `post`.** They are what `--stages`, the folders, the bus, `status` and the cluster's jobs say.

### Plotting's off switch (P3)

- **The default is unchanged:** `stages` left out walks every stage but `report` (`schema/run.toml:187`), so plot and stats run.
- **What turns them off, today, with no new code:**
  - `[errand] stages = ["pre", "points", "combine", "post"]`, for every configuration of the file;
  - a configuration's own `stages`, for that configuration;
  - `heimdall run … --stages pre,points,combine,post`, for one job;
  - `stats` alone off: `stages` without `stats`.
- **What still happens:** the plot document is written, and the run says `plot: not drawn (no plot stage): heimdall plot <A>/<E>/<R> draws it`. On Slurm the finish job follows the configuration's stages (`cluster.finish_stages`).
- **Where it is said today:** one row of `watching`'s table (`docs/stable/guide/watching.md:18`), a line in `plots-statistics` (`:13`), and `[errand] stages`'s notes in the generated reference. A user reading `plots` (the plotting guide) does not find it.
- **Built:**
  - a section "Plots and statistics off" in the plotting guide's live overlay (`docs/live/plot-off.md`, `affects: plots, plots-statistics, errand-file`), with the three forms above and what still happens;
  - `[errand] stages`'s and `[cfg.stages]`'s notes saying how to leave plot and stats out, regenerated into the reference;
  - a test that each form leaves no `plots/` and no `statistics/` drawn, and that the document is still written.
- **Not a tool:** plot stays a stage. A tool is a process with an identity that reruns. Plot is Heimdall's engine over the record:
  - it decides what to redraw by its own stamps;
  - it has a lock and a drawing pool;
  - `heimdall plot`, `stats` and `report` re-enter it from outside a run.

### One-off plots (P4, gated)

- **`heimdall plot <folder> -o DIR`:** a folder's `plot.toml` drawn into `DIR` instead of beside it. Its pages, plots, statistics and stamps all go there; to be checked at P0 against `RunFolders.pages`.
- **ROOT in a plot document:** a member's `yodas` may name a `.root` file. It is converted into the assembled file by overlay's uproot reader, moved to a module both use.
- **No new command:** overlay stays the one-off for loose files, and `plot -o` is the one-off for documents.

## Gate 1 (2026-12-07): answered, every item as recommended but 9 and 10

1. **When a point writes several YODA products, draw them all** (assembled per point), not only the first. *Recommended: all.*
2. **The same object path in two of a point's files is refused**, naming both. The alternative is to keep each as a separate curve labelled by file. *Recommended: refuse.*
3. **`plot_from`** on `[cfgs.<name>]`, inherited from `[errand]`; left out, every YODA product. *Recommended: yes, this name and place.*
4. **`.yoda.gz` products drawn.** *Recommended: yes.*
5. **Post products drawn as curves:** not in this plan; an issue. *Recommended: an issue.*
6. **`{ before = [...] }` / `{ after = [...] }` as the chain's first and last entries,** refused elsewhere. *Recommended: yes.* The alternative is a scope on the tool table (`[tools.merge] once = "after"`), which hides the order in the tool table.
7. **`pre`/`post` keys read until 2027-01-01**, the date every alias has, and said once. Then a rewrite script for your work dirs, on your order, dry run first. *Recommended: yes.*
8. **`[errand] pre`/`post`** (shared by every configuration): kept under the new names `[errand] before` / `after`, in the chain's group form. *Recommended: yes.* The alternative is to retire the errand-level form and require each configuration's chain to say it.
9. **Plotting opt-in:** *answered: no.* Plot and stats stay on by default; how to turn them off is documented (P3). The developer chose this over the recommendation.
10. **`stats` following `plot` into opt-in:** *moot under item 9.* `stats` can still be left out alone, and P3 documents that too.
11. **P4 (`plot -o`, ROOT members) in this plan,** as its last phase. *Recommended: yes, after P1–P3.*
12. **Order:** P1 (plot inputs) first, then P2 (scopes), P3 (off switch), P4 (one-offs). *Recommended: as said.*

**Assumptions until corrected:**
- Two Rivets in one point run different analyses, or one analysis with different options. Two copies of the same analysis with the same options are a mistake, refused by item 2.
- Nothing outside Heimdall reads a plot document's `yoda` key.
- No change here alters what an identity or a seed hashes. If one would, the step stops and it comes back as a question.

## Phases, each a round, in this order

| Phase | Builds | Verified when |
|---|---|---|
| [P0 · audit](P0_audit.md) | every reader of `yoda_of`, `Member.yoda`, a plot document's `yoda`, `pre`/`post`, the default `stages`; `RunFolders.pages` for `-o` | an audit file names each touch point with `file:line` |
| [P1 · plot inputs](P1_plot_inputs.md) | the assembled file per point; `plot_from`; `.yoda.gz`; `yodas` in the document, `yoda` still read; the duplicate refusal | tests: two Rivets' objects on one page; `plot_from` narrowing; a duplicate refused; an old document drawn unchanged |
| [P2 · scopes](P2_scopes.md) | `before`/`after` in the chain; `pre`/`post` read and said; `[errand] before`/`after` | tests: the post and pre fixtures plan the same identities in both spellings; misplaced entries refused |
| [P3 · off switch](P3_off_switch.md) | the documented ways to leave plot and stats out; the stages' notes; the live doc | tests: each form draws no pages and measures nothing, the document still written; the default still draws |
| [P4 · one-offs](P4_one_offs.md) | `plot <folder> -o DIR`; ROOT members via the shared uproot reader | tests: a fixture folder drawn into a scratch `-o`, nothing written beside it; a ROOT member drawn |

## Always / Never

- **Always:**
  - one path per point name downstream of `point_yodas`;
  - an old plot document still drawn;
  - a retired key said once and read until its date;
  - each phase's live doc in its commit (`docs/live/plot-inputs.md`, `docs/live/chain-scopes.md`, `docs/live/plot-off.md`).
- **Never:**
  - change what a pre or post stage's identity hashes;
  - rename the stages or their folders;
  - rewrite a work dir but by the script, on order;
  - make plot a tool;
  - change the default `stages`.

## Not yet specified

- The assembled file's `/_XSEC` and `/_EVTCOUNT` when two Rivets read one point's events (P0 reads what each Rivet writes).
- Where the cached per-point file lives for a shard (`plots/inputs/<point>/shards/<tag>.yoda`, as `derived/` does).

## Decision log

- 2026-12-07: written from the conversation. Combine left out, as round 46 already made it a tool's work. Plot kept a stage, with opt-in by the default `stages`. Gate 1 asked.
- 2026-12-07: gate 1 answered; plot and stats stay on by default (items 9, 10), the rest as recommended; plan approved.

## Progress

- [x] Plan written (2026-12-07).
- [x] Gate 1 answered; plan approved (2026-12-07).
- [x] Phase files written (2026-12-07).
- [ ] Written as an implementation round.
