---
id: live-plot-inputs
summary: every YODA product a point writes is drawn, assembled per point; plot_from names which; .yoda.gz read; yodas in the plot document
affects: plots, plots-figures, plot-stage, errand-file, outputs
issue: none
code: framework/runner/plot_data.py, framework/runner/plotdoc.py, framework/runner/plot_checks.py, framework/schema/run.toml
---

# Plot inputs (live)

## Now holds

- **A point's pages read every YODA product it writes** (round 49 P1, design 23): each product of the chain, not a copy's, ending `.yoda` or `.yoda.gz`, in the chain's order (`plot_data.sources_of`). Before, only the first `.yoda` product was read, and a second Rivet's was left out unsaid.
- **One file a point:** a point with one such product is read from it as it is. With several, they are assembled into `<cache>/<A>/plots/<E>/<R>/inputs/<point>.yoda` (`plot_data.assembled`): every product's objects in order, Rivet's counters (`/_XSEC`, `/_EVTCOUNT`, their `/RAW/` twins and weight variations) from the first alone, since every Rivet of a point counts the same events. It is made once its products are all on disk and again when one changes (a stamp of their sizes and times), so the pages, figures and statistics read one file per point as before (`yoda_of`, `Member.yoda`).
- **An object in two products is refused:** `point 'A': '/JETS/d01-x01-y01' is in both jets.yoda and dis.yoda`, hint to name one in `plot_from`. Two Rivets of different analyses, or of one analysis with other options (`/ANA:OPT=x/…`), never collide.
- **`plot_from`** (`[errand]`, inherited, or a configuration's own): the products read, by output name, in its order (`plot_from = ["dis.yoda"]`). A name no point writes as a YODA product is refused at plan time (`plot_checks.check_plot_from`), naming the products the points have. A plot setting: in no identity, so changing it reruns nothing.
- **`.yoda.gz` products** are read as they are, gzipped.
- **The plot document:** a member (or shard) with one product keeps `yoda = "…"`, unchanged, so an existing document and its stamps stay as they are; one with several writes `yodas = [...]`, in order. `load` reads both. A member is complete when every product it names is on disk.

## Decisions

- **V589** A point's pages read all its YODA products, assembled into one cached file a point, an object in two of them refused and the counters taken from the first; `plot_from` narrows and orders them, refused at plan time when a name is no point's product, and is in no identity. A document names one product as `yoda`, as before, and several as `yodas`. Gave up: drawing each product as a curve of its own (a duplicate object would need a label per file); writing `yodas` for every member, which would have redrawn every existing Run.

## Stable pages need

- `plots`, `plot-stage`: a point's products all read, assembled under `inputs/`; the duplicate refusal; `plot_from`.
- `errand-file`, `outputs`: `plot_from`; `.yoda.gz` products drawn; a document's `yodas`.
