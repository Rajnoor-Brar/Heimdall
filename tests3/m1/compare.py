"""M1's comparison (round 62 PM1): `python tests3/m1/compare.py <old> <new>`, each a root holding `records/` and
`results/` (the `HEIMDALL_*` roots one run used). Point by point, by each provenance's point name:

- identities and seeds (`provenance.json`);
- verdicts: complete when a `.complete` lies beside its provenance;
- products: every `.yoda` and `.root` under `results/` by its path there, YODA by each object's values and errors,
  ROOT by its histograms' contents (`tests3/products.py`: /RAW/ exactly, the rest within 1e-6).

It writes `compare.txt` beside the two roots and exits 0 only when every point is equal. It names no work dir: it
takes paths."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))         # tests3/, for products
from products import differing, products, read_root, read_yoda      # noqa: E402


def points(root: Path) -> dict[str, dict]:
    """Each point (or shard) by its name: its identity, seed and verdict."""
    out = {}
    for path in sorted((root / "records").rglob("provenance.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        name = data.get("point")
        name = name.get("name") if isinstance(name, dict) else str(name)
        out[name] = {"identity": data.get("identity"), "seed": data.get("seed"),
                     "verdict": "complete" if (path.parent / ".complete").exists() else "incomplete"}
    return out


def compare(old: Path, new: Path) -> tuple[list[str], bool]:
    lines, equal = [], True
    ours, theirs = points(old), points(new)
    lines.append(f"points: {len(ours)} old, {len(theirs)} new")
    for name in sorted(ours.keys() | theirs.keys()):
        a, b = ours.get(name), theirs.get(name)
        if a is None or b is None:
            lines.append(f"  {name}: only in {'new' if a is None else 'old'}")
            equal = False
            continue
        wrong = [key for key in ("identity", "seed", "verdict") if a[key] != b[key]]
        lines.append(f"  {name}: " + ("equal" if not wrong else
                                      "; ".join(f"{k} {a[k]!r} old, {b[k]!r} new" for k in wrong))
                     + f" ({b['verdict']})")
        equal &= not wrong
    paths = {old: products(old / "results"), new: products(new / "results")}
    lines.append(f"products: {len(paths[old])} old, {len(paths[new])} new")
    for rel in sorted(paths[old].keys() | paths[new].keys()):
        a, b = paths[old].get(rel), paths[new].get(rel)
        if a is None or b is None:
            lines.append(f"  {rel}: only in {'new' if a is None else 'old'}")
            equal = False
            continue
        read = read_yoda if rel.endswith(".yoda") else read_root
        wrong = differing(read(a), read(b))
        lines.append(f"  {rel}: " + ("equal" if not wrong else f"{len(wrong)} objects differ: {', '.join(wrong[:5])}"))
        equal &= not wrong
    lines.append("M1: every point equal" if equal else "M1: blocked, a difference above")
    return lines, equal


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: compare.py <old root> <new root>", file=sys.stderr)
        return 2
    old, new = Path(argv[0]), Path(argv[1])
    lines, equal = compare(old, new)
    text = "\n".join(lines) + "\n"
    (new.parent / "compare.txt").write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if equal else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
