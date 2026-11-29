# 08 · Vocabulary: one word, one concept

Source: `Prompt.md`: "confusing, insufficient or poor vocabulary (the same word used for different concepts in code, or the same concept with different words)"; the developer's word in this session that the run actions' overlap (03, 3.7) is a vocabulary issue. Stage 1, read at `fc70439`. Each row cites where the word is used that way.

## Findings

### 8.1 "run" names five things · high · confirmed by reading
| Meaning | Where |
|---|---|
| the command, `heimdall run` | the parser |
| a job in the registry, named `N`, `pid:N` or `id:<tail>` | `--queued-to RUN`, `runs --resume RUN`, `-i RUN` (11 `metavar="RUN"`, `cli.py`) |
| a Run, the folder `<A>/<E>/<R>` | `rank`'s and `diff`'s `RUN` (`cli.py:160`, `353`), `plot RUN` in help, `RunFolders` |
| v3's `[errand] run`: the configuration to run | `schema/v3.toml` (`configuration = "run"`) |
| `[heimdall.run]`: the run command's options | `cli.heimdall_flags` |
So `rank RUN` and `runs --resume RUN` take different things under one metavar. **Proposed (gate Q8.1):** a *job* is what the registry lists and `runs` acts on (metavar `JOB`); a *Run* is the folder `<A>/<E>/<R>` (metavar `RUN`); v3's key is `configuration` again or `use`; the command stays `run`. **Check:** every `metavar` is `JOB` or `RUN` by that rule, and the help never says "a run: N, pid:N…".

### 8.2 "set" is an override and a group of pages · high · confirmed by reading
`--set KEY=VALUE` overrides a value in seven commands (`run`, `plot`, `status`, `check`, `clean`, `migrate`, `cluster`); `plot --sets NAMES` picks page sets; `rank --set SET` (`cli.py:162`) picks one statistics set. So `heimdall rank X --set default` and `heimdall plot X --set plot.logy=true` read alike and mean unrelated things. **Proposed:** the override is `--with KEY=VALUE` or `-D KEY=VALUE` (gate Q8.2); `--sets` stays the page sets, and `rank` takes `--sets` too. **Check:** no option named `--set` means a page set.

### 8.3 "points" picks three different things · medium · confirmed by reading
`run --points SEL`: which points run (`cli.py:70`); `plot --points SEL`: a one-off page set of those points, in the order given (`:123`); `diff --points SEL`: which points are compared (`:356`). `plot`'s is a set, not a filter. **Proposed:** `--points` filters in all three; plot's ad hoc set is `--sets points=SEL`. **Check:** `--points` has one help sentence, shared.

### 8.4 Statistics: stats, statistics, metrics, numbers, measure, score, rank · medium · confirmed by reading
`[stats]` and `[plot] statistics` and the folder `statistics/`; `--stats-only`, `--no-stats`, `--restat`; a metric is "a statistic" in `[plot.statistics]`'s doc and "metric" in `legend_metric`; the pass is "measure" (`plot.measure`) and "the numbers" in help; `[ranking]` was `[score]`, and the command `rank`. **Proposed:** *statistics* is the stage and its folder (`stats` the short form); a *metric* is one quantity it computes; *measure* the verb; *rank* the reading of them. **Check:** the schema's docs and the help use those four words only.

### 8.5 The queue's and the actions' words · high · confirmed by reading · closed 01/P5.2
03, 3.5 and 3.7: queued to / after / behind / predecessor; held; heads a queue of its own; forget meaning two things; stop on a queued run. The table there is this file's row.

### 8.6 "tag", "label", "name", "title" · medium · confirmed by reading
"tag" names three things: already I-153. Beside it, a configuration has `name`, `label` and `title` (`schema/run.toml:292-309`), a Run has a tag and labels (`heimdall tag`), a page has `titles` and `labels`, and a quantity has `tags` and `labels`. **Proposed:** a design-plan table of each word's one meaning, then the schema's docs rewritten to it; the keys move only where two keys mean one thing. **Check:** the table exists, and `explain` on each key gives the table's word.

### 8.7 v2's words in a v3 user's messages · medium · confirmed by reading
The model speaks v2 (`configuration`, `event_count`, `tools`, `sweeps`) and v3 files say `run`, `events`, `chain`, `vary` (`schema/v3.toml`), so an error can name a key the user never wrote. Already I-21; 06, 6.1 removes v2 and with it the second vocabulary. **Check:** I-21's own.

### 8.8 Key spelling · low · confirmed by reading
`logx`, `logy` beside `x_range`, `x_gutter`; `queued-to` beside snake_case everywhere (06, 6.5); `event_count` (v2) and `events` (v3). **Check:** one spelling rule in `docs/rules/code.md` (`Names`), and the schema test refuses a key that breaks it.
