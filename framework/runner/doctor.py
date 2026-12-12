"""`heimdall u-env stack doctor`: what this machine's stack and Heimdall can do, checked.

The packages' checks are their recipes' (`[[packages.<name>.verify]]` in recipes/toolkits/, run by
recipes/verify.py through recipes/build_stack.py), with a scan of every program and library for
libraries that no longer resolve. Heimdall's own rows follow: the system, where things are, and the
framework's apps. Nothing here names a tool: what a package must do is in its recipe.

`--record` writes this machine's summary to recipes/support/<platform>-<host>.toml, the support
matrix's rows; `--matrix` prints the matrix from every file there.
"""

from __future__ import annotations

import datetime
import os
import platform
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from . import plugins
from .paths import apps_dir, find_work, heimdall_root

RESULTS = ("ok", "MISSING", "FAIL", "n/a")


def builder():
    return plugins.load(heimdall_root() / "recipes" / "build_stack.py", "build_stack")


def loaded(bs):
    """The recipes, settings and placeholders of the stack this shell has loaded: Himinbjorg's, or an
    isolated toolkit's ($HEIMDALL_STACK), with that toolkit's changes."""
    stack = os.environ.get("HEIMDALL_STACK", "")
    _, settings, packages = bs.options([f"packages=@{stack}"] if stack else [])
    return settings, packages, bs.context(settings)


def stack_rows() -> list[dict]:
    """Every recipe installed in the loaded stack: its name, version, how ("built", "changed" since, "ready-made"
    from conda-forge, "installed" another way, "failed"), its folder. Derived each time (stamps, the base's
    conda-meta, machine.toml's choices): there is no file of it to go stale."""
    bs = builder()
    _, packages, c = loaded(bs)
    rows = []
    for name, p in packages.items():
        now = "" if p.get("kind") == "external" else bs.state(name, p, c)
        if not now:
            continue
        ready = bs.ready_made(p)
        folder = (c["base"] if ready or (name == "python" and c["base"]) else c["venv"] if name == "python"
                  else f"{c['inst']}/{p.get('install', name)}" if p.get("kind") != "none" else "")
        version = "?" if now == "installed" else str(p.get("release", "—"))    # not built here: unknown
        if ready:                                                  # conda-forge's version
            version = c["conda_meta"].get(bs.conda_name(p), "?").split("-")[0]
        rows.append({"package": name, "version": version, "how": "built" if now.startswith("built") else now,
                     "folder": folder})
    return rows


def stack_toml() -> str:
    """`heimdall u-env stack status --toml`: stack_rows as TOML, for scripts (generated each time)."""
    import tomli_w
    bs = builder()
    _, _, c = loaded(bs)
    return tomli_w.dumps({"stack": c["inst"], "base": c["base"],
                          "packages": {r["package"]: {k: v for k, v in r.items() if k != "package"} for r in stack_rows()}})


#: `heimdall u-env stack status`' columns, and its --json keys (stack_rows'; `folder` the whole path in JSON).
STACK_COLUMNS = [("package", "package"), ("version", "release"), ("how", "state"), ("folder", "folder")]


def stack_status() -> list[str]:
    """`heimdall u-env stack status`: every recipe installed in the loaded stack (its release, its state, its
    folder), then the libraries a module may require (env/stack.toml) with their versions."""
    from .house_render import render
    bs = builder()
    _, packages, c = loaded(bs)
    out = [f"the stack: {c['inst']}" + (f" (@{c['stack']}, C++{c['cxx_std']})" if c["stack"] else ""),
           bs.base_line(c).replace("base:    ", "the base:  ", 1)]
    rows = [{**row, "folder": "base" if c["base"] and row["folder"] == c["base"] else "venv" if row["folder"] == c["venv"]
             else Path(row["folder"]).name if row["folder"] else ""} for row in stack_rows()]
    out += render(rows, STACK_COLUMNS, as_json=False, indent="  ").split("\n")
    if not rows:
        out.append("  (nothing installed: python3 recipes/build_stack.py)")
    if any(row["how"] == "installed" for row in rows):
        out.append("  (installed: there, but not built by build_stack.py here; its version is below, or in heimdall u-env stack doctor)")
    out += ["", "libraries a module may require (env/stack.toml), and the programs' versions:"]
    out += ["  " + line for line in plugins.load(heimdall_root() / "env" / "stack.py", "stack").versions()]
    return out


def first_line(argv: list[str]) -> str:
    try:
        out = subprocess.run(argv, capture_output=True, text=True, timeout=30, encoding="utf-8")
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return ((out.stdout or out.stderr).strip().splitlines() or [""])[0][:70]


def system_rows() -> list[tuple[str, str, str, str]]:
    if sys.platform == "darwin":
        os_name = f"macOS {platform.mac_ver()[0]}"
    else:
        try:
            os_name = dict(line.split("=", 1) for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines()
                           if "=" in line).get("PRETTY_NAME", "Linux").strip('"')
        except OSError:
            os_name = platform.system()
    rows = [("system", "os", "ok", f"{os_name} {platform.machine()}")]
    for program in ("c++", "gfortran", "cmake", "make"):
        rows.append(("system", program, "ok", first_line([program, "--version"])) if shutil.which(program)
                    else ("system", program, "MISSING", "not on PATH"))
    rows.append(("system", "python", "ok", f"{platform.python_version()} ({sys.executable})"))
    return rows


#: Where a missing TeX piece comes from, said with it (round 43 P4.5): the system's TeX until Heimdall's own lands (P6).
TEX_HINT = {"lualatex": "Heimdall's own: python3 recipes/texlive.py install; or apt: latexmk texlive-luatex "
                        "(recipes/settings.toml); or [stats.summary.layout] engine = \"pdflatex\"",
            "pdflatex": "Heimdall's own: python3 recipes/texlive.py install; or apt: latexmk "
                        "texlive-latex-recommended texlive-latex-extra (recipes/settings.toml)"}


def tex_in_use() -> tuple[str, str]:
    """Which TeX latexmk is (round 43 P6.3): Heimdall's own (recipes/texlive.py, under <stack>/texlive/), preferred,
    or the system's; Heimdall's there but not first on PATH is said."""
    from .paths import installs_dir
    found = shutil.which("latexmk")
    ours = sorted((installs_dir() / "texlive").glob("*/bin/*/latexmk"))
    if found and ours and Path(found).resolve().parent == ours[-1].resolve().parent:
        return "ok", f"Heimdall's TeX Live {ours[-1].parents[2].name} ({ours[-1].parents[2]})"
    if ours:
        return "MISSING", f"Heimdall's TeX Live is in {ours[-1].parents[2]} but not first on PATH: source gjallarhorn.sh"
    return ("ok", f"the system's ({Path(found).parent})") if found else ("MISSING", "no TeX: latexmk not on PATH")


def tex_rows() -> list[tuple[str, str, str, str]]:
    """The documents' TeX (round 43 P4.5, V598): which TeX (tex_in_use), latexmk and each engine with its version, then each engine's packages
    and files, by kpsewhich (documents/typeset.py's NEEDS). A document whose engine lacks one is its web page alone."""
    from documents import typeset
    rows = [("tex", "in use", *tex_in_use())]
    for program in ("latexmk", *typeset.SWITCH):
        rows.append(("tex", program, "ok", first_line([program, "--version"])) if shutil.which(program)
                    else ("tex", program, "MISSING", "not on PATH"))
    for engine in typeset.SWITCH:
        lacking = typeset.missing(engine)
        files = [f for f in lacking if "." in f]
        said = (f"{', '.join(files[:4])}{' …' if len(files) > 4 else ''} not found by kpsewhich" if files
                else "all found by kpsewhich") + (f"; {TEX_HINT[engine]}" if lacking else "")
        rows.append(("tex", f"{engine}'s packages", "MISSING" if lacking else "ok", said))
    return rows


def heimdall_rows() -> list[tuple[str, str, str, str]]:
    work = find_work()
    rows = [("heimdall", "where", "ok", f"heimdall={heimdall_root()} work={work or '-'}")]
    if not os.environ.get("HEIMDALL_ENV_LOADED"):
        rows.append(("heimdall", "environment", "MISSING", "not loaded: source gjallarhorn.sh (or launch.sh on macOS)"))
    apps = sorted(apps_dir().glob("*.exe")) if apps_dir().is_dir() else []
    rows.append(("heimdall", "framework apps", "ok" if apps else "n/a",
                 f"{len(apps)} built" if apps else "not built yet: heimdall utils build --framework"))
    return rows


def report(quick: bool = False) -> list[tuple[str, str, str, str]]:
    bs = builder()
    _, packages, c = loaded(bs)
    return [*system_rows(), *tex_rows(), *bs.doctor_rows(packages, c, dict(os.environ), quick=quick), *heimdall_rows()]


def render(rows: list[tuple[str, str, str, str]], colour: bool) -> list[str]:
    paint = {"ok": "32", "MISSING": "33", "FAIL": "31", "n/a": "2"}
    width = max(len(r[1]) for r in rows) if rows else 10
    out, last = [], None
    for package, check, result, note in rows:
        if package != last:
            out.append(f"{package}")
            last = package
        shown = f"\033[{paint[result]}m{result:7}\033[0m" if colour else f"{result:7}"
        out.append(f"  {check:{width}}  {shown}  {note}".rstrip())
    counts = {r: sum(1 for row in rows if row[2] == r) for r in RESULTS}
    out.append("")
    out.append("summary: " + ", ".join(f"{name} {counts[name]}" for name in RESULTS))
    return out


def support_file() -> Path:
    system = "macos" if sys.platform == "darwin" else (platform.system().lower() or "unknown")
    host = platform.node().split(".")[0] or "machine"
    return heimdall_root() / "recipes" / "support" / f"{system}-{host}.toml"


def record(rows: list[tuple[str, str, str, str]]) -> Path:
    """This machine's row of the support matrix: when, what, and what did not pass."""
    revision = first_line(["git", "-C", str(heimdall_root()), "rev-parse", "--short", "HEAD"])
    versions = {package: note for package, check, result, note in rows if check == "version" and result == "ok"}
    lines = [f"# {support_file().name} — `heimdall u-env stack doctor --record` on this machine; the support matrix's row (doc:stack)",
             f'date     = "{datetime.date.today().isoformat()}"',
             f'platform = "{next((n for p, c, r, n in rows if c == "os"), "")}"',
             f'heimdall = "{revision}"',
             "counts   = { " + ", ".join(f'"{r}" = {sum(1 for row in rows if row[2] == r)}' for r in RESULTS) + " }",
             "", "[versions]", *(f'{package} = "{text}"' for package, text in versions.items()),
             "", "[problems]",
             *(f'"{package}: {check}" = "{result}: {note}"'.replace("\\", "/")
               for package, check, result, note in rows if result in ("MISSING", "FAIL"))]
    path = support_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def matrix() -> list[str]:
    files = sorted((heimdall_root() / "recipes" / "support").glob("*.toml"))
    if not files:
        return ["no machine has recorded its checks yet: heimdall u-env stack doctor --record"]
    out = [f"{'machine':28} {'date':11} {'heimdall':9} {'ok':>4} {'FAIL':>5} {'MISSING':>8}  platform"]
    for file in files:
        data = tomllib.loads(file.read_text(encoding="utf-8"))
        counts = data.get("counts", {})
        out.append(f"{file.stem:28} {data.get('date', ''):11} {data.get('heimdall', ''):9} {counts.get('ok', 0):>4} "
                   f"{counts.get('FAIL', 0):>5} {counts.get('MISSING', 0):>8}  {data.get('platform', '')}")
        for problem, text in data.get("problems", {}).items():
            out.append(f"{'':28} {problem}: {text}"[:160])
    return out


def main(quick: bool = False, record_it: bool = False, show_matrix: bool = False) -> int:
    if show_matrix:
        for line in matrix():
            print(line)
        return 0
    rows = report(quick=quick)
    for line in render(rows, sys.stdout.isatty() and not os.environ.get("NO_COLOR")):
        print(line)
    if record_it:
        print(f"recorded: {record(rows)}")
    return 1 if any(row[2] == "FAIL" for row in rows) else 0
