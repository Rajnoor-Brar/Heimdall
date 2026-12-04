---
id: live-quantity-labels
summary: a quantity's label, LaTeX shown wherever a reader sees the quantity; the vocabulary's labels; an axis's unit
affects: errand-file, plots-sets, plots-style
issue: none
---

# Quantity labels (live)

## Now holds

- **`[quantities.<q>] label`** (round 40): what a reader sees for the quantity, in LaTeX, checked as a point's label is (TLatex refused, its LaTeX the hint). A compound quantity's label is its first field's; its later fields have none.
- **The vocabulary's labels:** `framework/schema/quantities.toml` gives each of its words a `label`: `energies` `$E$`, `sqrts` `$\sqrt{s}$`, `beam_a` `beam A`, `beam_b` `beam B`, `beams`, `PDF`, `events`, `threads`. A tool folder's declared word may give one too (`quantities.DECLARING`).
- **The one reader:** `quantities.quantity_label(quantity, axis=False)`: the errand's label, else the vocabulary's, else the name. With `axis=True`, `label [unit]` when the vocabulary gives a unit that the label does not already hold. A pseudo-quantity (`@run`, `@mark`, …) is its name.
- **The Run's plot document** carries a quantity's label in its `[quantities.<q>]`, written only when set, so the plot stage draws it.
- **Where a reader sees it** (round 40 P4), by `quantity_label`:
  - a page's fixed lines, `label = value` (`legend.quantities`), and the title of a hidden quantity's key (`docs/live/legend.md`);
  - a scan figure's x title, with the unit;
  - a derived axis: `[plot.derived.<d>] axis_label`, left out its source's label with the part, `$E$ (part 1)`; a part's label without `label` is `<its label> = <part>` (it was `<name> = <part>`);
  - the landscape's axis titles and its title, with the unit (`statstable.quantity_labels` reads them from the Run's plot document); its CSV's cells and its file's name keep the names;
  - the summary's Best by value: its tables' titles and their groups, `label = value`; the tables' keys keep the names;
  - a report's source facts: "the curve `label` = tag".
- **Not yet by its label:** the summary web page's landscape captions, and a report's summary drawn from a statistics table (no document at hand there): rounds 42 and 43.
- **Never a label:** an identity (a label reruns nothing), a folder or file name, a tag, a config key, a CSV cell, the terminal, `--plan`. Those keep the name a user types.

## Decisions

- **V539** A quantity's label is LaTeX, shown wherever a reader sees the quantity and never where a user types it; it is in no identity (`identity.identity_parts` never reads the quantity table) and rides in the Run's plot document only when set.
- **V540** The vocabulary gives default labels, and an axis title adds the vocabulary's unit, `label [unit]`. `quantity_label` lives in `quantities` (rank 1), the vocabulary's reader: `values`, which `quantities` imports, cannot read it without a cycle.
- **V541** A derived axis has a label of its own, `axis_label`, defaulting to its source's label with the part; its parts' default labels are `<axis label> = <part>`. Its tags are unchanged.
- **What a reader sees changes for the vocabulary's words:** with nothing set, a site that shows `pdf`, `energies` or `sqrts` now shows `PDF`, `$E$`, `$\sqrt{s}$` (V540, the developer's L6); a user's own quantity reads as before.

## Stable pages need

- `errand-file`: `[quantities.<q>] label`.
- `sweeps`: the vocabulary's `label` (V540), its header comment's row.
- `plots-sets`: `[plot.derived.<d>] axis_label` and the derived defaults (V541); where a quantity is shown by its label.
- `plots-style`: the fixed lines and the scan figure's x title by the label.
