# P6 · Delphes: shards and copies merged by `hadd`

## The work

- **An `hadd` merger folder** (ROOT's `hadd`, from the stack): `{partial:output}` then `{shards}`.
- **Delphes's `[shard]`:** `handler = "hadd"`, `append = {}`. No `stack`: a tree of two sub-processes concatenated without weights would be wrong, so it is refused.
- **Delphes's `[copies]`:** `merge = "hadd"`. Copies of Delphes fed by Pythia's dealing, where detector simulation is the slow tool.
- **The count check:** the merged tree's entries equal the sum of the inputs'.

## Checks

- A Delphes fixture with 2 shards and with 2 copies, each merged, entries summed.
- `stack` on Delphes refused.

Blocked by: P4 (shards), P1 (copies).
