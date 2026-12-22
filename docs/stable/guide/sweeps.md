---
id: sweeps
summary: recipes for points: the points expression (products and sums), value specs and bundles, fixed values, native keys, analysis options, several configurations
code: framework/core/errand/sweep.py, framework/core/errand/quantities.py, framework/core/errand/config.py, framework/schemas/quantities.toml
---

# Sweeps and points

No `points` means one point, with every active quantity at its `fixed` point. Every key: [quantities](../../reference/settings/errand.md).

**On this page:** [A sweep, a grid, listed points](#a-sweep-a-grid-listed-points) · [Quantities that move together](#quantities-that-move-together) · [Fixed values](#fixed-values) · [Choosing values](#choosing-values) · [Where a quantity goes](#where-a-quantity-goes) · [Several configurations](#several-configurations)

## A sweep, a grid, listed points

`points` (in `[errand]`, inherited, or `[cfgs.<name>]`) is one expression: a quantity's name, a product `{ … }`, or a sum `[ … ]`.

```toml
[cfgs.pdf]
points = "pdf"                                   # a point per PDF: a page per histogram, a curve per PDF

[cfgs.energy_pdf]
points      = { energies = "all", pdf = "all" }  # 4 × 4 = 16 points, energies slowest
plot_points = ["energies"]                       # a page folder per energy; the PDFs are the curves

[cfgs.some]
points = { pdf = ["NNPDF23lo", "MSTW08lo"], seed = "all" }   # 2 × every seed

[cfgs.no_qed]
points = { pdf = "!*_qed" }                                  # every pdf but the QED sets
```

- **A product** `{ q = values, … }` is every combination, the first key slowest, each quantity one axis taking the values its spec chose ([choosing values](#choosing-values)). Bands, totality, merges and reports read it as the grid it is. `points = "pdf"`, `["pdf"]`, `{ pdf = "all" }` and `[{ pdf = "all" }]` are the same.
- **A sum** `[term, …]` of two or more terms is one group of listed points: each term's rows in order, a point twice kept once (the plan says so). A quantity a term leaves out takes its `fixed` value; with none fixed, the point sets nothing for it and the card's own value stands. A point is named by the tags of every quantity the expression names.

  ```toml
  # ptref fixed at "e", pthat at "i": 10 points, a_e_i a_f_i … g_e_j h_e_i h_e_j
  points = [{ pdf = ["a", "b", "c"], ptref = ["e", "f"] }, { pdf = ["g", "h"], pthat = ["i", "j"] }]
  ```

`plot_points` names the quantities that make pages; every other quantity named makes curves. `plot_points` and `combine` must be among the names, each row of a sum must set a `plot_points` quantity, and a sum's quantity is no set's band or merge axis (write it as one product). A product inside a product's values is refused: quantities that move together are one quantity with fields.

## Quantities that move together

One quantity, with fields: a row per point, a value per field.

```toml
[quantities.collision]                 # points = "collision": beams and nucleus together
fields = { energies = "energies", nucleus = { pythia = "PDF:nPDFBeamA" } }
fixed  = "p"
points = [
  { tag = "p",  energies = [130, 9], nucleus = 2212,       label = "$e$p" },
  { tag = "Au", energies = [100, 9], nucleus = 1000791970, label = "$e$Au" },
]
```

## Fixed values

```toml
[cfgs.mpi]
points = "pt0ref"
fixed = { energies = "18x275" }        # over the quantity's own fixed, for this configuration
```

A fixed point is a tag, an exact value, or `"#N"`. `-D cfgs.mpi.fixed.energies=10x100` changes it for one job.

**A quantity no configuration uses** (none varies, fixes or picks a tool by it) is said once on stderr, `quantity 'jet_dr' is declared but no configuration varies or fixes it: unused this run`, and the run goes on: it writes into no card and is in no point's identity. A configuration naming a quantity the file does not declare is still refused.

**A quantity's label**, `[quantities.<q>] label`, is the LaTeX a reader sees for it wherever it is shown (a page's fixed lines, a scan's x title, a derived axis, the summary's tables, a report), never where it is typed: tags, keys, file names, the terminal. The vocabulary (`framework/schemas/quantities.toml`) gives its words a label and a unit (`energies` is `$E$`); an axis title adds the unit. A label is in no identity.

## Choosing values

One value spec chooses values of a quantity wherever values are chosen: a set's `where`, `pages`, `curves`, `merge` and `reference`, a `fixed` value, and `--points q=<spec>`. It is `"all"`, a bundle's name, a tag, a glob of tags, `"!tag"` or `"!glob"` (left out), a number (the value equal to it), `"#N"` (the N-th value), or a list of those, taken in the order written, each value once; a list of exclusions alone is every other value. A part naming no value is refused with the quantity's tags. `fixed` takes exactly one value (`fixed = "best"` takes a one-value bundle). `--points pdf=nnpdf_*` keeps the points whose `pdf` the spec names.

```toml
[quantities.pdf.bundles]
lo    = ["NNPDF23lo", "NNPDF40_lo", "MSHT20lo_as130"]
qed   = ["*_qed"]
nnpdf = { include = ["lo", "qed"], tags = ["!MSHT20lo_as130"] }   # lo and qed, without MSHT
```

A bundle's rules: [errand-file](errand-file.md).

## Where a quantity goes

The vocabulary (`framework/schemas/quantities.toml`, and each tool's `quantities.toml`) already maps `energies`, `pdf`, `sqrts`, `beams`, `events` and more. Anything else names its target with `to`:

```toml
[quantities.pt0ref]
to     = { pythia = "MultipartonInteractions:pT0Ref" }   # a native key, per tool table or tool
points = [
  { tag = "pt30", value = 3.0, label = '$p_{T0}^{\mathrm{ref}}$ = 3.0 GeV' },
  { tag = "pt32", value = 3.2, label = '$p_{T0}^{\mathrm{ref}}$ = 3.2 GeV' },
]

[quantities.radius]
to     = { "rivet/photo_eic" = "R" }   # an analysis option, as its .info declares it
points = [{ tag = "r04", value = 0.4 }, { tag = "r07", value = 0.7 }]

[quantities.replica]
to     = { "pythia/seed" = true }      # a replica: the same physics, its own seed
points = [{ tag = "s1", value = 1 }, { tag = "s2", value = 2 }]
```

An entry with a `/` or `true` makes the entries the only consumers. An override equal to the base card's own value is written, but does not change the identity.

An analysis option its `.info` does not declare is refused: Rivet would ignore it and give identical curves. Each variant is a curve on the object's page, labelled `… [R=0.4]`.

**Each value is its own generation:** a three-point option sweep runs Pythia three times. To avoid that, keep the events once as a file, with the generator in a group of its own, and analyse them in another configuration.

## Several configurations

```toml
[errand]
sweep_runs = ["pdf", "energies"]       # heimdall run jets: these, in order. true: every one, in file order
```

Each makes an ordinary Run. All are checked before the first starts, so a typo in the last costs nothing. With a terminal or `--detach` they are a queue: one worker a Run, the next starting when the one before ends, each with its own `heimdall runs` entry, log and `[N]`. A failed Run lets the next start; a stopped one holds the rest until `heimdall runs --dispatch`; `heimdall runs -w` follows each in turn. Without a terminal they run one after another in one process. A shell loop can do none of that. `heimdall run jets pdf` still runs only `pdf`.

A configuration may also choose a tool by a quantity, `chain = [["@generator", "rivet"]]`: [chains](chains.md).
