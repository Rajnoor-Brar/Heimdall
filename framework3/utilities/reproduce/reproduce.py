"""`heimdall u-rec reproduce records/…/<point>/provenance.json` (rank 6, round 64 P10b; V77): today's `cmd_reproduce` and
`same_contents` (`runner/cli_house.py`, copied, split). The point runs again through the new staff, `run … --points
<name> --rerun --wait`, its stages `pre,points,combine` (a drawing is no product of a point's), into its own
`.cache/<A>/reproduce/<identity>/records/` and `results/`; then each product is compared with the original's."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from core.primitives import formats
from core.primitives.errors import HeimdallError
from core.primitives.paths import cache_root, heimdall_root, results_root, unportable
from core.tools import planning, record
from core.tools.request import RunRequest

#: The stages a reproduction runs: what makes a point's products.
STAGES = "pre,points,combine"


def reproduce(provenance: str, anyway: bool = False, out=print) -> int:
    """The point again, exactly as it ran, never over the original. The setup must still be the one that ran (the
    identity the provenance records), else it says what changed and stops, unless `anyway`. A random seed is the
    recorded one; any other seed follows from the identity, as it did."""
    path = Path(provenance)
    if path.is_dir():
        path = path / "provenance.json"
    try:
        record_ = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise HeimdallError(f"cannot read {path}: {error}", hint="give a finished point's provenance.json")
    record.check_format(record_, path)
    config_file, key, name = unportable(record_["config_file"]), record_["configuration"], record_["point"]
    for line in record.revision_changes(record_.get("git", {})):    # the code may differ, though the setup does not
        print(f"warning: {line}", file=sys.stderr)
    given = list(record_.get("sets", []))                     # the -D overrides it ran with
    planned = planning.build_plans(RunRequest(config=config_file, overrides=tuple(given)), key)
    plan = next((p for p in planned.every if p.point.name == name), None)
    if plan is None:
        raise HeimdallError(f"configuration '{key}' has no point '{name}' any more", where=config_file)
    if plan.identity != record_["identity"]:
        out(f"the setup of {name} changed since it ran ({record_['identity'][:12]} → {plan.identity[:12]}):")
        for line in record.why(plan):
            out(f"  {line}")
        if not anyway:
            raise HeimdallError("not reproduced: this would be a different point", hint="--anyway runs today's setup with its seed")
    where = cache_root() / record_["project"] / "reproduce" / record_["identity"][:12]
    sets = []
    if planned.configuration.seed == "random":                      # in the file's own names
        sets = ["-D", f"cfgs.{key}.seed={record_['seed']}"]
    argv = [sys.executable, "-P", "-m", "core.cli", "run", config_file, key, "--points", name, "--rerun", "--stages", STAGES,
            "--wait", *[x for item in given for x in ("-D", item)], *sets]
    tree = str(heimdall_root() / "framework3")
    env = dict(os.environ, HEIMDALL_RECORDS=str(where / "records"), HEIMDALL_RESULTS=str(where / "results"),
               PYTHONPATH=os.pathsep.join([tree, *([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])]))
    out(f"reproducing {record_['run']} · {key} · {name} (seed {record_['seed']}) in {where}")
    sys.stdout.flush()
    code = subprocess.run(argv, env=env).returncode
    if code != 0:
        return code
    original, again_ = plan.res, where / "results" / plan.res.relative_to(results_root())

    same = True
    for made in sorted(f for f in again_.rglob("*") if f.is_file() and not f.name.endswith(".json")):
        rel = made.relative_to(again_)
        before = original / rel
        verdict = same_contents(before, made) if before.is_file() else "missing in the original"
        same = same and verdict in ("identical", "the same values")
        out(f"  {rel}: {verdict}")
    return 0 if same else 1


def same_contents(a: Path, b: Path) -> str:
    """Two products compared by what they hold (V77): a YODA file object by object (values and errors),
    a ROOT file histogram by histogram (uproot), anything else byte for byte. Bytes alone differ for
    the same physics: a copied Rivet's merge order and ROOT's write times are in the files."""
    if hashlib.sha256(a.read_bytes()).digest() == hashlib.sha256(b.read_bytes()).digest():
        return "identical"
    try:
        if formats.is_yoda(a):
            import yoda

            def table(path):
                out = {}
                for key, obj in yoda.read(str(path)).items():
                    vals = [obj.vals()] if hasattr(obj, "vals") else []
                    errs = [obj.errs()] if hasattr(obj, "errs") else []
                    out[key] = (obj.type(), repr(vals), repr(errs))
                return out
            return "the same values" if table(a) == table(b) else "differs"
        if a.suffix == ".root":
            import numpy as np
            import uproot

            def histograms(path):
                with uproot.open(path) as file:
                    return {k: np.asarray(file[k].values()).tolist() for k in file.keys(cycle=False)
                            if hasattr(file[k], "values") and callable(getattr(file[k], "values"))}
            return "the same values" if histograms(a) == histograms(b) else "differs"
    except ImportError:
        return "differs in bytes (not read: no yoda/uproot)"
    return "differs"
