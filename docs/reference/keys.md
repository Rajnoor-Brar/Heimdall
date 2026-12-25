---
id: keys
summary: every setting in one line each, for grep: key, type, default
code: framework/schemas, framework/schemas/style/base.toml, recipes/config/settings.toml
generated: true
---

# Every key

`key | type | default`. Generated. What each does: `heimdall explain <key>`, or its settings page.

```
file.master | string | -
file.import | string or list of strings or tables | -
file.presets | true or false or list of strings | -
file.drop | list of strings | -
file.vars | table | -
file.meta | table | -
errand.name | string | -
errand.assignment | string | -
errand.configuration | string | -
errand.serial | integer or table | -
errand.prefix | list of strings | -
errand.suffix | list of strings | -
errand.events | integer | -
errand.threads | integer | 1
errand.library | true or false or string | true
errand.stages | list of strings | ["pre", "points", "combine", "post", "plots", "stats"]
errand.draw | list of strings | -
errand.plot_from | list of strings | -
errand.description | string | -
errand.mark | string | -
errand.sweep_runs | true or false or list of strings | false
errand.notify | string | "none"
errand.chain | list | -
errand.points | string or list or table | -
errand.plot_points | list of strings | -
errand.combine | list of strings or table | -
errand.shards | integer | -
errand.shard_events | integer | -
errand.spares | integer | -
errand.stage_weights | table | {'pre': 0.05, 'prepare': 0.05, 'points': 0.85, 'combine': 0.03, 'post': 0.03, 'stats': 0.02, 'plot': 0.02, 'report': 0.0, 'pack': 0.0, 'sync': 0.0}
errand.task_weights | table | {'prep': 0.05, 'compute': 0.9, 'wrap': 0.05}
errand.chain_weights | table | {}
errand.before | list | -
errand.after | list | -
errand.generate_cards | list of strings | -
errand.seed | string or integer | "identity"
errand.commands | list | -
cfgs.<name>.extends | string | -
cfgs.<name>.serial | integer or table | -
cfgs.<name>.prefix | list of strings | -
cfgs.<name>.suffix | list of strings | -
cfgs.<name>.name | string | -
cfgs.<name>.folder | string | -
cfgs.<name>.title | string | -
cfgs.<name>.description | string | -
cfgs.<name>.mark | string | -
cfgs.<name>.needs | string or list of strings or table | -
cfgs.<name>.events | integer or list of integers | -
cfgs.<name>.threads | integer | -
cfgs.<name>.library | true or false or string | -
cfgs.<name>.stages | list of strings | -
cfgs.<name>.draw | list of strings | -
cfgs.<name>.plot_from | list of strings | -
cfgs.<name>.points | string or list or table | -
cfgs.<name>.plot_points | list of strings | -
cfgs.<name>.combine | list of strings or table | -
cfgs.<name>.shards | integer | -
cfgs.<name>.shard_events | integer | -
cfgs.<name>.stage_weights | table | -
cfgs.<name>.task_weights | table | -
cfgs.<name>.chain_weights | table | -
cfgs.<name>.spares | integer | -
cfgs.<name>.chain | list | -
cfgs.<name>.generate_cards | list of strings | -
cfgs.<name>.before | list | -
cfgs.<name>.after | list | -
cfgs.<name>.fixed | table | -
cfgs.<name>.vars | table | -
cfgs.<name>.data | table | -
cfgs.<name>.slurm | table | -
cfgs.<name>.seed | string or integer | "identity"
cfgs.<name>.local | table | -
quantities.<q>.shape | string or list | -
quantities.<q>.to | string or table | -
quantities.<q>.gravity | integer or table | -
quantities.<q>.format | string | -
quantities.<q>.description | string | -
quantities.<q>.label | string | -
quantities.<q>.bundles | table | -
quantities.<q>.points | list | -
quantities.<q>.fixed | string or integer or number | -
quantities.<q>.fields | table | -
quantities.<q>].points rows.tag | string or integer or number | required
quantities.<q>].points rows.value | string or integer or number or true or false or list or table | -
quantities.<q>].points rows.label | string | -
quantities.<q>].points rows.style | table | -
tools.<name>.uses | string | -
tools.<name>.card | string or list | -
tools.<name>.input | string or list | -
tools.<name>.output | string or list | -
tools.<name>.timeout | number | -
tools.<name>.stall_after | number | -
tools.<name>.status | string | -
tools.<name>.filters | string | -
tools.<name>.executable | string | -
tools.<name>.arguments | list | -
tools.<name>.consumes | list of strings | -
tools.<name>.config | table | -
tools.<name>.streamable | true or false | -
tools.<name>.consumes_events | true or false | -
tools.<name>.settings | table | -
tools.<name>.cores | integer | -
tools.<name>.core_weight | number | -
tools.<name>.copies | integer | 1
tools.<name>.keep | true or false | true
plot.objects | list of strings | -
plot.sets | list of integers or strings or lists or tables or table | -
plot.looks | table | -
plot.derived | table | -
plot.across | table | -
plot.across_from | table | -
plot.only_import_used | true or false | true
plot.draw | list of strings | -
plot.split | integer | -
plot.workers | integer | 4
plot.max_tasks_per_child | integer | 100
plot.stop_grace | number | 10
plot.style_file | string | -
plot.titles | table | -
plot.data | table | -
plot.output | table | -
plot.text | table | -
plot.axes | table | -
plot.curves | table | -
plot.ratio | table | -
plot.label | table | -
plot.fits | list of tables | -
plot.pads | list of tables | -
plot.legend | table | -
plot.heat | table | -
plot.figures | table | -
plot.output.formats | list of strings | ["pdf"]
plot.output.numbers | true or false | true
plot.output.working | true or false | false
plot.axes.auto_range | true or false | true
plot.axes.range_pad | integer | 0
plot.axes.x.range | list of numbers or strings | -
plot.axes.x.gutter | number | -
plot.axes.x.categories | list of strings | -
plot.axes.x.label | string | -
plot.axes.y.range | list of numbers or strings | -
plot.axes.y.gutter | number | 0.5
plot.axes.y.label | string | -
plot.curves.band | list of strings | -
plot.curves.between | list of tables | -
plot.curves.normalise | string or true or false | false
plot.curves.void_empty | true or false | false
plot.curves.min_entries | integer | 0
plot.data.use | true or false | true
plot.data.file | string | -
plot.data.legend | string | "Data"
plot.data.map | table | -
plot.ratio.show | true or false | false
plot.legend.header | string | -
plot.legend.metric | string | "none"
plot.legend.names | string or list or table | "auto"
plot.figures.<name>.class | string | "defined"
plot.figures.<name>.type | string | -
plot.figures.<name>.name | string | -
plot.figures.<name>.objects | list of strings | -
plot.figures.<name>.view | string | -
plot.figures.<name>.stats | string | -
plot.figures.<name>.weight | number | -
plot.figures.<name>.op | string | -
plot.figures.<name>.x | string | -
plot.figures.<name>.y | string | -
plot.figures.<name>.pages | list of strings | -
plot.figures.<name>.columns | integer | -
plot.figures.<name>.configurations | list of strings | -
plot.figures.<name>.labels | list of strings | -
plot.across_from.runs | list of strings | ["*"]
plot.across_from.prefer | string | "last"
plot.across_from.ignore | list of strings | -
stats.sets | list of strings or tables or table | -
stats.compute | list of strings | -
stats.objects | list of strings | -
stats.reference | string or table | -
stats.normalise | string or true or false | -
stats.void_empty | true or false | -
stats.min_entries | integer | -
stats.auto_range | true or false | -
stats.range_pad | integer | -
stats.metrics | list of strings | -
stats.summary | table | -
stats.best_n | integer | 5
stats.formats | list of strings | "default"
stats.landscape | true or false | true
stats.landscape_map | string or list | "default"
stats.centres | string | "mid"
stats.lens | string | "drawn"
stats.lenses | table | -
stats.observables | table | -
ranking.metrics | list of strings or table | -
ranking.cost | string | "thresholds"
ranking.thresholds | table | -
ranking.weights | table | -
ranking.weights_by | string | "equal"
ranking.over_metrics | string | "rms"
ranking.over_categories | string | "rms"
ranking.over_objects | string | "rms"
ranking.category_weights | table | -
ranking.priors | table | -
ranking.stratum_weights | string | "peer"
ranking.objects_by | string | "equal"
ranking.debias | true or false | false
ranking.by | string or list of strings | -
ranking.baseline | string or table | -
ranking.veto_loss | number | -
ranking.gates | true or false or list of strings | false
ranking.aggregate | string | "rms"
ranking.trim | number | 0.2
ranking.trim_min | integer | 5
ranking.bootstrap | integer | 200
ranking.dominated | true or false | false
ranking.head_to_head | string | -
ranking.detail | true or false | false
report.title | string | -
report.subtitle | string | -
report.from | list of strings | -
report.output | string | -
report.template | string | -
report.section | list of tables | -
report.tools | list of strings | -
report.layout | table | -
report.method | true or false | true
report.context | string | "first"
report.section.title | string | required
report.section.note | string | -
report.section.from | list of strings | -
report.section.pages | list of strings | -
report.section.set | string | "totality"
report.section.batches | list of strings | -
report.section.layout | string | "pages"
report.section.columns | integer | -
report.section.label | string | "folder"
report.section.optional | true or false | false
report.section.compare | list of strings | -
report.section.stats | list of strings | -
report.section.include | list of strings | -
report.section.bars | list of strings | -
report.section.files | list of strings | -
report.section.tools | list of strings | -
report.section.hide | list of strings | -
report.section.plot | table | -
slurm.time | string | -
slurm.partition | string | -
slurm.partitions | table | -
slurm.account | string | -
slurm.qos | string | -
slurm.constraint | string | -
slurm.gres | string | -
slurm.memory | string | -
slurm.cpus | integer | 0
slurm.max_running | integer | 0
slurm.cores | integer | 0
slurm.sizes | list of integers | -
slurm.max_jobs | integer or table | 0
slurm.stop_before | string | ""
slurm.spread | true or false | false
slurm.task_order | string | "prepare_balanced"
slurm.mail | string | -
slurm.setup | list of strings | []
slurm.image | string | -
slurm.sbatch | list of strings | []
slurm.pre | table | -
slurm.finish | table | -
slurm.sync | list of strings | []
slurm.sync_job | table | -
slurm.build | table | -
slurm.login_cores | integer | 4
slurm.port | integer | 0
slurm.advertise | string | ""
slurm.replace | integer | 3
slurm.retire_after | integer or string | "30m"
tools.merge.equivalent | flag | true
tools.rivet.analyses | list | required
tools.rivet.options | table | -
tools.rivet.flags | list | -
tools.rt2yd.select | list | -
tools.rt2yd.divide_width | flag | false
tools.yd2rt.select | list | -
plot.output.size | list | [4.67, "auto"]
plot.output.aspect | number | 0.8
plot.output.background | string | "#ffffff"
plot.output.dpi | integer | 300
plot.output.font | string | "palatino"
plot.output.margins.left | number | 0.125
plot.output.margins.right | number | 0.032
plot.output.margins.top | number | 0.066
plot.output.margins.bottom | number | 0.092
plot.text.title | number | 10.0
plot.text.labels | number | 8.0
plot.text.legend | number | 9.0
plot.text.header | number | 9.0
plot.text.page_title | number | 12.0
plot.text.corner | number | 9.0
plot.text.side | number | 9.0
plot.curves.palette | string | "distinct"
plot.curves.width | number | 0.8
plot.curves.lines | list | ["solid", "dashed", "dashdot", "dotted"]
plot.curves.x_bars | true or false | true
plot.curves.errors | string | "bars"
plot.curves.fill | string | "none"
plot.curves.fill_style | string | "solid"
plot.curves.hatch_width | number | 1.0
plot.curves.stack | true or false | false
plot.curves.alpha | number | 0.9
plot.curves.band_alpha | number | 0.25
plot.curves.band_style | string | "solid"
plot.curves.fill_alpha | number | 0.25
plot.curves.colour_by | string | "auto"
plot.curves.colour_by_after | integer | 8
plot.curves.colormap | string | "viridis"
plot.curves.colormap_range | list | [0.0, 1.0]
plot.curves.min_spread | true or false | false
plot.curves.order | string | "document"
plot.curves.highlight | integer | 0
plot.data.colour | string | "#000000"
plot.data.marker | string | "circle"
plot.data.marker_size | number | 2.5
plot.data.alpha | number | 1.0
plot.data.x_bars | true or false | true
plot.data.errors | string | "split"
plot.axes.tick_length | number | 9.0
plot.axes.ticks_all_sides | true or false | true
plot.axes.grid | string | "major"
plot.axes.titles_at_ends | true or false | true
plot.axes.title_pad | list | [2.0, "auto"]
plot.axes.label_offset | number | 3.5
plot.axes.frame_width | number | 0.6
plot.axes.symlog_linear | number | 1.0
plot.axes.edge_labels | string | "inside"
plot.axes.grid_look.major.colour | string | "auto"
plot.axes.grid_look.major.alpha | number | 1.0
plot.axes.grid_look.major.width | number | 0.5
plot.axes.grid_look.major.style | string | "solid"
plot.axes.grid_look.minor.colour | string | "auto"
plot.axes.grid_look.minor.alpha | number | 1.0
plot.axes.grid_look.minor.width | number | 0.5
plot.axes.grid_look.minor.style | string | "solid"
plot.axes.x.scale | string | "auto"
plot.axes.x.ticks | string | "auto"
plot.axes.x.minor | string | "auto"
plot.axes.x.grid | string | "auto"
plot.axes.x.integer | string | "centre"
plot.axes.x.category_rotation | string | "auto"
plot.axes.x.flow | string | "none"
plot.axes.x.flow_max | integer | 4
plot.axes.y.scale | string | "auto"
plot.axes.y.ticks | string | "auto"
plot.axes.y.minor | string | "auto"
plot.axes.y.grid | string | "auto"
plot.axes.y.exponent | string | "label"
plot.axes.y.margin | number | 0.1
plot.axes.z.scale | string | "auto"
plot.legend.position | string | "auto"
plot.legend.inset | list | [12.0, 12.0]
plot.legend.spacing | number | 1.2
plot.legend.symbol | number | 12.0
plot.legend.gap | number | 5.0
plot.legend.header_gap | string | "auto"
plot.legend.scale | number | 1.0
plot.legend.quantities | string | "none"
plot.legend.quantities_at | string | "top-left"
plot.legend.data_marker | string | "special"
plot.legend.key | true or false | true
plot.legend.key_colour | string | "#000000"
plot.legend.flag | true or false | false
plot.ratio.heights | list | [5.0, 2.0]
plot.ratio.range | list | [0.5, 1.5]
plot.ratio.limits | list | [0.0, 3.0]
plot.ratio.scale | string | "linear"
plot.ratio.log_limits | list | [0.001, 10.0]
plot.ratio.ticks | string | "auto"
plot.ratio.minor | string | "auto"
plot.ratio.decimals | true or false | true
plot.ratio.grid | string | "auto"
plot.ratio.unity | true or false | false
plot.ratio.gap | number | 4.0
plot.heat.map | string | "viridis_r"
plot.heat.whole_bins | true or false | true
plot.heat.min_spread | true or false | false
stack.machine | string | ""
stack.downloads | string | ""
stack.base | string | "conda"
stack.base_python | string | "3.12"
stack.base_gcc | string | "15"
stack.base_glibc | string | ""
stack.base_packages | list | []
stack.base_pypi | list | []
stack.base_tries | integer | 3
stack.base_wait | integer | 60
stack.packages | string | "core"
stack.from | string | "source"
stack.cores | integer | 0
stack.root_cores | integer | 0
stack.cxx_std | integer | 17
stack.opt_flags | string | "-O2"
stack.graphics | string | "ON"
stack.geant4_data | string | "ON"
stack.cuda_arch | string | "native"
stack.setup_extra | list | []
stack.verify | true or false | true
stack.shell_rc | true or false | true
stack.python_packages | list | (a long list)
stack.ufo_models | list | []
stack.openloops_processes | list | ["ppllj"]
stack.pdf_sets | list | (a long list)
stack.env.CXXFLAGS | string | "{cxxflags}"
stack.env.VIRTUAL_ENV | string | "{venv}"
stack.env.LHAPDF_DATA_PATH | string | "{dir_lhapdf}/share/LHAPDF"
```
