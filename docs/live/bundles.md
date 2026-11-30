---
id: live-bundles
summary: one value spec chooses a quantity's values everywhere (sets, fixed, --points q=); a quantity's bundles name groups of its values, read with it and written into the plot document
affects: plots-sets, sweeps, errand-file
issue: I-201
---

# One value spec, and bundles (live)

## Now holds

- **A value spec** chooses values of one quantity (`values.resolve`): `"all"`, a bundle's name, a tag, a glob of tags, `"!tag"` or `"!glob"` (left out), a number (a value equal to it), `"#N"` (the N-th value, 1-based), or a list of those. Its values come in the order written, each once; a list of only exclusions is every other value. A part naming no value is refused with the quantity's tags and a did-you-mean.
- A set's `where`, `pages`, `curves`, `merge` and `reference` read it (`sweep_sets.resolve`); `fixed` reads it as exactly one value (`values.one`: a tag, then `#N`, then an exact value, then any spec of one value, so `fixed = "best"` takes a one-value bundle); `--points q=<spec>` keeps the points whose `q` the spec names (`--points pdf=nnpdf_*`, `--points pdf=lo`).
- **Bundles** are a quantity's named groups of values:

  ```toml
  [quantities.pdf.bundles]
  lo    = ["NNPDF23lo", "NNPDF40_lo", "MSHT20lo_as130"]
  qed   = ["*_qed"]
  nnpdf = { include = ["lo", "qed"], tags = ["!MSHT20lo_as130"] }   # lo and qed, without MSHT
  no_mc = { include = ["all"], tags = ["!*MC*"] }                   # every value but the MC sets
  ```

  - A bundle is a list of specs, or `{ tags = [...], include = [...] }`: the bundles it includes first, in the order named (`"all"` among them), then its tags; each value once, `!` removing.
  - Read with the quantity (`config._quantity`, `values.read_bundles`), and a compound quantity's fields share them. Refused at load, naming the bundle and the quantity: a bundle named `all` or like a tag, an include naming no bundle of the quantity, bundles including each other (`a → b → a`), a bundle holding no value.
  - The plot document writes them, resolved, as tags lists under `[quantities.<q>].bundles`, and reads them back, so a document's sets name them with no errand file. A document without `bundles` reads as before.

## No longer holds

- `--points q=tag` matching one exact tag only; `fixed` and sets reading two different resolvers.

## Decisions

- **V451** One resolver for every choice of values: a set, `fixed`, `--points` and the points grammar read one spec, so a word that works in one place works in all.
- **V452** A bundle includes bundles, `all` among them, in the order named, then its own tags: a group is built from groups without restating them, and `!` trims what was included.

## Stable pages need

- `plots-sets`: the filter bullet names the value spec and bundles.
- `sweeps`: the value spec, bundles and `--points q=<spec>`.
- `errand-file`: `[quantities.<q>].bundles`.
