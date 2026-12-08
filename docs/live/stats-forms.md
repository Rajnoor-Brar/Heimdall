---
id: live-stats-forms
summary: round 42's bridged stats forms refused (round 50 P6, Z1): each old form names its new one and forge/rewrites/stats_forms.py, which rewrites a work dir's files
affects: ranking, errand-file, plots-statistics, validation, guide-failures
issue: none
code: framework/runner/config.py, framework/runner/config_check.py, framework/runner/measures.py, framework/stats/settings.py, framework/stats/spec.py, framework/stats/chain.py, framework/stats/method.py
---

# The old stats forms refused (live)

## Now holds

- **Each old form is refused**, naming its new form and the script (round 50 P6.1, R42 A15, Z1); `stats.settings.SCRIPT` is the hint's last words, `forge/rewrites/stats_forms.py rewrites it`. Round 42's bridges (X6) read each one as the new and said so; they are gone with their lines and the record's `over_pages read as over_objects`.

  | Old form | Refused by | Says |
  |---|---|---|
  | `over_pages` in `[ranking]` or a plot set's own `ranking` | `config._old_stats_forms` as a file is read; `config_check.ranking_rules`; `settings.settings_of` (a sidecar's, a command's) | `over_pages is over_objects (round 50)`, hint `over_objects = 'median' (…)` |
  | `[stats] sets` (or `compute`) naming a plot set and no stat set | `config._old_stats_forms`; `spec.sets_of` | `[stats] sets names the plot set both: write [stats.sets.both] like = "plot:both"` |
  | a `weights` glob keyed by a plot set's page (`NNPDF*/d02*`) | `measures.refuse_page_weights`, at the stage, where the observables are known | `weights 'NNPDF*/d02*' is keyed by a page: a weight is an observable's`, hint `'d02*' = 3.0 (…)` |
  | `[stats] bars` | `config._retired` (P2.1) | the strata view |
  | `[plot.figures.<f>] class = "metric"` | the figure classes (P1.3) | a stat set's `+metric:` view |
  | a report section's `cells` | `config_check.check_report` (P5) | `batches` |
  | `{cell}` in a page text | `plot_checks.refuse_renamed`, at plan time and as a document is drawn | `{batch}` |

- **A page-keyed glob** is one that matches no observable by its name, its last part or its YODA path, while its own last part matches one: a glob on an object's path (`/ATLAS_…/d03*`) still weighs it, and passes. `chain.weight_of` no longer reads a glob by its last part, so such a glob weighs nothing.
- **The record's mean over a point's observables** is named `over_objects` (`method.pages_stage`), the key it is set by; `Settings.over_pages` and `Settings.read_as` are gone, as is a stat set's `bridged` (set.json no longer holds it).

## Stable pages need

- `ranking`: `over_objects` alone; the bridges and `over_pages` out.
- `errand-file`: `[stats] sets` as a list names stat sets only.
- `validation`: the old forms among what a file is refused for as it is read (`config._old_stats_forms`), each naming its new form and the script.
- `guide-failures`: nothing; its `config.py` moved by the refusals above, none a failure it describes.
