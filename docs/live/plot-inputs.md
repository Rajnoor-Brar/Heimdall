---
id: live-plot-inputs
summary: every YODA product a point writes is drawn, assembled per point; plot_from names which; .yoda.gz read; yodas in the plot document
affects: plots, plots-figures, plot-stage, errand-file, outputs, overlay, commands
issue: none
code: framework/runner/plot_data.py, framework/runner/plotdoc.py, framework/runner/plot_checks.py, framework/schema/run.toml, framework/runner/cli_plot.py, framework/runner/hepfiles.py, framework/runner/overlay.py
---

# Plot inputs (live)

## Now holds

- **A point's pages read every YODA product it writes** (round 49 P1, design 23): each product of the chain, not a copy's, ending `.yoda` or `.yoda.gz`, in the chain's order (`plot_data.sources_of`). Before, only the first `.yoda` product was read, and a second Rivet's was left out unsaid.
- **One file a point:** a point with one such product is read from it as it is. With several, they are assembled into `<cache>/<A>/plots/<E>/<R>/inputs/<point>.yoda` (`plot_data.assembled`): every product's objects in order, Rivet's counters (`/_XSEC`, `/_EVTCOUNT`, their `/RAW/` twins and weight variations) from the first alone, since every Rivet of a point counts the same events. It is made once its products are all on disk and again when one changes (a stamp of their sizes and times), so the pages, figures and statistics read one file per point as before (`yoda_of`, `Member.yoda`).
- **An object in two products is refused:** `point 'A': '/JETS/d01-x01-y01' is in both jets.yoda and dis.yoda`, hint to name one in `plot_from`. Two Rivets of different analyses, or of one analysis with other options (`/ANA:OPT=x/…`), never collide.
- **`plot_from`** (`[errand]`, inherited, or a configuration's own): the products read, by output name, in its order (`plot_from = ["dis.yoda"]`). A name no point writes as a YODA product is refused at plan time (`plot_checks.check_plot_from`), naming the products the points have. A plot setting: in no identity, so changing it reruns nothing.
- **`.yoda.gz` products** are read as they are, gzipped.
- **The plot document:** a member (or shard) with one product keeps `yoda = "…"`, unchanged, so an existing document and its stamps stay as they are; one with several writes `yodas = [...]`, in order. `load` reads both. A member is complete when every product it names is on disk.
- **`heimdall plot <target> -o DIR`** (round 49 P4, a one-off): the one target's document (a Run's, or a folder's `plot.toml`) written into `DIR/plot.toml` with each member's and shard's products by absolute path and its `complete` as its record says now (`cli_plot.exported`), then `DIR` drawn as a folder holding a plot document: pages, statistics and stamps in `DIR`, its working files under `.cache/<A>/plots/elsewhere/`, nothing written beside the target. `DIR` is new, empty, or one an earlier `-o` of the same document wrote (its `.exported` names the source); anything else, the document's own folder, or a target naming several documents is refused. Drawing `DIR` again later is `heimdall plot DIR`.
- **A ROOT file as a member's product:** a document's `yoda`/`yodas` may name a `.root`; its TH1s and TGraphs are converted to Scatter2Ds in the member's assembled file (`hepfiles.root_text`, overlay's reader moved to `hepfiles.root_curves`, uproot imported there alone). A merged sweep's file (App_yd2rt's, a curve per point) is refused as a member, naming `heimdall u-res overlay`. A chain's `.root` products are never read for pages: its YODA is.
- **The ROOT reader skips directories:** it lists a file's keys with their classes (`classnames()`), so a histogram in a directory (`ANA/d01`) is read as `/ANA/d01`; before, `overlay` failed on a directory key.

## Decisions

- **V589** A point's pages read all its YODA products, assembled into one cached file a point, an object in two of them refused and the counters taken from the first; `plot_from` narrows and orders them, refused at plan time when a name is no point's product, and is in no identity. A document names one product as `yoda`, as before, and several as `yodas`. Gave up: drawing each product as a curve of its own (a duplicate object would need a label per file); writing `yodas` for every member, which would have redrawn every existing Run.

## Stable pages need

- `plots`, `plot-stage`: a point's products all read, assembled under `inputs/`; the duplicate refusal; `plot_from`.
- `errand-file`, `outputs`: `plot_from`; `.yoda.gz` products drawn; a document's `yodas`.
- `plots`, `overlay`, `commands`: `plot -o DIR`; a ROOT member.
