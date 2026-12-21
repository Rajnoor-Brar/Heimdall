---
id: colormaps
summary: every colour map heat.map, curves.colormap, [stats] landscape_map and [report] take, by source
code: framework/schemas/style/colormaps.toml, framework/schemas/style/colormaps_matplotlib.toml, framework/core/primitives/colormaps.py
generated: true
---

# Colour maps

Generated from the colour maps' files; change them there (`make colormaps` for matplotlib's). Every name also takes `_r`, its reverse: `batlow_r`. A key takes a name, or the stops of a map of its own: `map = ["#ffffff", {"0.3" = "#fdd49e"}, "#7f0000"]` (a plain colour evenly between its positioned neighbours, the ends at 0 and 1 unless positioned). A style layer names its own under `[colormaps]` (a config's `[plot.colormaps]`): `ember = ["#ffffff", "#ef6548", "#7f0000"]`.

## matplotlib

matplotlib's own, as the installed matplotlib has them.

`Accent`, `afmhot`, `autumn`, `berlin`, `binary`, `Blues`, `bone`, `BrBG`, `brg`, `BuGn`, `BuPu`, `bwr`, `cividis`, `CMRmap`, `cool`, `coolwarm`, `copper`, `cubehelix`, `Dark2`, `flag`, `gist_earth`, `gist_gray`, `gist_grey`, `gist_heat`, `gist_ncar`, `gist_rainbow`, `gist_stern`, `gist_yarg`, `gist_yerg`, `GnBu`, `gnuplot`, `gnuplot2`, `gray`, `Grays`, `Greens`, `grey`, `Greys`, `hot`, `hsv`, `inferno`, `jet`, `magma`, `managua`, `nipy_spectral`, `ocean`, `okabe_ito`, `Oranges`, `OrRd`, `Paired`, `Pastel1`, `Pastel2`, `pink`, `PiYG`, `plasma`, `PRGn`, `prism`, `PuBu`, `PuBuGn`, `PuOr`, `PuRd`, `Purples`, `rainbow`, `RdBu`, `RdGy`, `RdPu`, `RdYlBu`, `RdYlGn`, `Reds`, `seismic`, `Set1`, `Set2`, `Set3`, `Spectral`, `spring`, `summer`, `tab10`, `tab20`, `tab20b`, `tab20c`, `terrain`, `turbo`, `twilight`, `twilight_shifted`, `vanimo`, `viridis`, `winter`, `Wistia`, `YlGn`, `YlGnBu`, `YlOrBr`, `YlOrRd`

## crameri

Fabio Crameri's Scientific colour maps 8.0 (MIT), each its published 256 colours: perceptually even and readable with colour-vision deficiency.

`acton`, `bam`, `bamako`, `bamO`, `batlow`, `batlowK`, `batlowO`, `batlowW`, `bilbao`, `broc`, `brocO`, `buda`, `bukavu`, `cork`, `corkO`, `davos`, `delphi`, `devon`, `fes`, `glasgow`, `grayC`, `hawaii`, `imola`, `lajolla`, `lapaz`, `lipari`, `lisbon`, `navia`, `nuuk`, `oleron`, `oslo`, `roma`, `romaO`, `ston`, `tofino`, `tokyo`, `turku`, `vik`, `vikO`

## heimdall

Heimdall's own: the summary tables' shades, palettes.toml's [report] scale and ratio.

`report_scale`, `report_ratio`
