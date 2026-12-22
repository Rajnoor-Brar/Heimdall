"""The plan recorder (round 61 P1a): every configuration of the fixture work, planned by today's code, written to
tests/fixtures/plans.json for the new tree's planning to be held against (tests/golden/test_plans.py).

Run with the base's Python, the stack loaded, from the worktree's root:

    taskset -c 0-5 nice -n 10 python tests/golden/record.py           # write plans.json
    taskset -c 0-5 nice -n 10 python tests/golden/record.py --check   # plan twice, compare, write nothing

It imports main's `framework/` as `runner`, and sets the `HEIMDALL_*` roots as tests/conftest.py does,
in `<forge>/scratch/v3/` (the same work, so the same build of its module programs and Rivet plugins, which the
identities hash): the fixture work synced there and its `make all` run. For each errand and each configuration it
plans as `heimdall run --plan` does (`session_plan.build_plans`), but for the plot checks, which the new tree's
planning leaves to the run command until `plots/` moves (round 61 F3): they are patched out, and what they would
have refused is recorded beside the plan as `plot_refusal`. A configuration the planning refuses records the
refusal's message and the module that raised it.

The identity golden (tests/golden/identity_parts.json) is not repeated here: this file holds what it lacks (round 61
F7). It is written once by hand; never to make a test pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "tests" / "fixtures" / "plans.json"
sys.path[:] = [p for p in sys.path if not p.rstrip("/").endswith("/framework")]
sys.path.insert(0, str(REPO / "tests"))
from support import LEGACY_REPO  # noqa: E402
sys.path.insert(0, str(LEGACY_REPO / "framework"))
sys.path.insert(1, str(Path(__file__).resolve().parent))

import summary  # noqa: E402

REAL_MACHINE = Path(os.environ.get("HIMINBJORG") or "~/Himinbjorg").expanduser()
FORGE = Path(os.environ.get("HEIMDALL_FORGE") or REAL_MACHINE / "forge")
SCRATCH = FORGE / "scratch" / "v3"
WORK = SCRATCH / "work"
PLOT_CHECKS = ("validate", "check_texts", "check_plot_from", "check_figures")


def _roots() -> None:
    """The roots tests/conftest.py sets, without pytest: the work synced and built, the shadow Himinbjorg."""
    sys.path.insert(0, str(REPO / "tests"))
    from conftest_roots import set_roots       # the one setup both use
    set_roots(REPO, REAL_MACHINE, FORGE, SCRATCH)
    os.environ["HEIMDALL"] = str(LEGACY_REPO)
    sys.path.pop(0)
    done = subprocess.run(["make", "-C", str(WORK), "--no-print-directory", "-j", str(os.cpu_count() or 1), "all"],
                          capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit("make in the scratch work failed:\n" + done.stdout[-3000:] + done.stderr[-3000:])


def _raiser(exc: BaseException) -> str:
    """The runner module whose code raised `exc`: the innermost frame under framework/runner/."""
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if "/framework/runner/" in f.filename]
    return Path(frames[-1].filename).stem if frames else ""


def collect() -> dict:
    from runner import errors, house, identity, paths, plot_checks, session_plan
    from runner import config as configmod
    from runner.request import RunRequest
    real = {name: getattr(plot_checks, name) for name in PLOT_CHECKS}
    out = {}
    for name in house.config_names():
        errand = configmod.load(name)
        for key in errand.configurations:
            request = RunRequest(config=name, configuration=key, plan=True)
            paths.forget_work()
            entry: dict = {}
            try:
                session_plan.build_plans(request, key)
            except errors.HeimdallError as exc:
                if _raiser(exc) in ("plot_checks", "plot_figures", "plotdoc"):
                    entry["plot_refusal"] = exc.message
            for check in PLOT_CHECKS:
                setattr(plot_checks, check, lambda *a, **k: None)
            try:
                planned = session_plan.build_plans(request, key)
                entry.update(summary.configuration(planned, session_plan.stages_of(request, planned.configuration),
                                                   identity, paths, str(SCRATCH)))
            except errors.HeimdallError as exc:
                entry.update({"refusal": exc.message, "raised_by": _raiser(exc)})
            finally:
                for check, function in real.items():
                    setattr(plot_checks, check, function)
            out[f"{name}|{key}"] = entry
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True,
                            check=True).stdout.strip()
    return {"commit": commit, "build_digest": summary.build_digest(WORK), "configurations": out}


def render(data: dict) -> str:
    """One configuration a line, so a change reads as a diff."""
    rows = [f"{json.dumps(k)}:{json.dumps(v, sort_keys=True, separators=(',', ':'))}"
            for k, v in sorted(data["configurations"].items())]
    head = (f'{{\n"build_digest":{json.dumps(data["build_digest"])},\n"commit":{json.dumps(data["commit"])},\n'
            '"configurations":{\n')
    return head + ",\n".join(rows) + "\n}\n}\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="plan twice and compare; write nothing")
    args = parser.parse_args()
    _roots()
    first = render(collect())
    if args.check:
        second = render(collect())
        same = first == second
        print(f"{len(json.loads(first)['configurations'])} configurations; twice {'byte-equal' if same else 'DIFFERENT'}"
              f" (sha256 {hashlib.sha256(first.encode()).hexdigest()[:16]})")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(first, encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}: {len(json.loads(first)['configurations'])} configurations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
