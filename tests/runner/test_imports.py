"""The runner's import rank (doc:runner), enforced.

A module may import only from its own rank or a lower one, and the import graph has no cycles.
A module missing from RANKS fails, so a new module has to be given its place. Tool plugins
(framework/tools/<tool>/render.py, framework/plot/<backend>/backend.py) may import only PLUGINS_MAY_IMPORT, and
never another plugin.
Both tables are runner/__init__.py's.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from runner import PLUGINS_MAY_IMPORT as PLUGIN_MAY_IMPORT, RANKS

REPO = Path(__file__).resolve().parents[2]
RUNNER = REPO / "framework" / "runner"
ENV = REPO / "framework" / "tools"


def runner_modules(root: Path = RUNNER) -> dict[str, Path]:
    """Every runner module by its dotted name under `root` (`report`, or `draw.report_tex` in a subpackage); a
    subpackage's `__init__.py` is its package's name."""
    found = {}
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        parts = list(path.relative_to(root).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            found[".".join(parts)] = path
    return found


def runner_imports(path: Path, root: Path = RUNNER) -> set[str]:
    """Runner modules imported by a file, at any depth (deferred imports count too), by dotted name: a relative
    import resolved against the file's package, the longest prefix that is a module kept."""
    modules = runner_modules(root)
    inside = path.is_relative_to(root)
    package = list(path.relative_to(root).parent.parts) if inside else []

    def known(dotted: list[str]) -> str | None:
        for end in range(len(dotted), 0, -1):
            if ".".join(dotted[:end]) in modules:
                return ".".join(dotted[:end])
        return None

    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".") if node.module else []
            if node.level:
                if not inside:
                    continue
                base = package[:len(package) - (node.level - 1)] if node.level > 1 else package
            elif module[:1] == ["runner"]:
                base, module = [], module[1:]
            else:
                continue
            for alias in node.names:                             # a submodule named by the import, else its module
                whole = base + module + [alias.name]
                name = ".".join(whole) if ".".join(whole) in modules else known(base + module)
                if name:
                    found.add(name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("runner."):
                    name = known(alias.name.split(".")[1:])
                    if name:
                        found.add(name)
    return found


def test_a_subpackage_module_needs_a_rank(tmp_path):
    """The helpers read a subpackage: its modules by dotted name, a relative import resolved against its package."""
    root = tmp_path / "runner"
    (root / "zz").mkdir(parents=True)
    (root / "__init__.py").write_text("", encoding="utf-8")
    (root / "a.py").write_text("x = 1\n", encoding="utf-8")
    (root / "zz" / "__init__.py").write_text("", encoding="utf-8")
    (root / "zz" / "m.py").write_text("from ..a import x\n", encoding="utf-8")
    assert set(runner_modules(root)) == {"a", "zz", "zz.m"}
    assert runner_imports(root / "zz" / "m.py", root) == {"a"}


def test_every_runner_module_has_a_rank():
    modules = set(runner_modules())
    assert modules <= set(RANKS), f"give these a rank in RANKS: {sorted(modules - set(RANKS))}"


def test_no_module_imports_upward():
    violations = []
    for name, path in runner_modules().items():
        for target in runner_imports(path):
            if target not in RANKS:
                violations.append(f"{name} imports unknown runner module {target}")
            elif RANKS[target] > RANKS[name]:
                violations.append(f"{name} (rank {RANKS[name]}) imports {target} (rank {RANKS[target]})")
    assert not violations, "\n".join(violations)


def test_plugins_import_only_the_allowed_modules():
    violations = []
    for render in sorted([*ENV.glob("*/render.py"), *(REPO / "framework" / "plot").glob("*/backend.py")]):
        extra = runner_imports(render) - PLUGIN_MAY_IMPORT
        if extra:
            violations.append(f"{render.relative_to(REPO)} imports {sorted(extra)}")
        tree = ast.parse(render.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                tools = {p.parent.name for p in ENV.glob("*/tool.toml")}
                # a folder's plugin module (rivet.render, …); the library of the same name (rivet's own
                # Python package, which the mpl backend reads .plot files with, V71) is not a plugin
                if any(n.split(".")[0] in tools and n.split(".")[1:2] in (["render"], ["backend"], ["provider"]) for n in names):
                    violations.append(f"{render.relative_to(REPO)} imports another tool plugin")
    assert not violations, "\n".join(violations)


def test_there_are_no_import_cycles():
    graph = {name: runner_imports(path) & set(RANKS) for name, path in runner_modules().items()}
    state: dict[str, int] = {}

    def visit(node: str, trail: list[str]) -> None:
        if state.get(node) == 1:
            raise AssertionError("import cycle: " + " -> ".join(trail + [node]))
        if state.get(node) == 2:
            return
        state[node] = 1
        for nxt in graph.get(node, ()):
            visit(nxt, trail + [node])
        state[node] = 2

    for module in graph:
        visit(module, [])


#: The plot stage reads YODA and Rivet's .plot files by definition, and hepfiles reads those formats for
#: everyone, formats the files it converts (HEPData's "Custom Rivet identifier"); every other module is the core.
PLOT_DOMAIN = {"plot", "plot_data", "plotdoc", "labels", "hepfiles", "formats"}
#: Words of the folder contract that are also a folder's name: "merge" is a key of [card] and [copies]
#: (and ".merge" the suffix of a copied table's merge step), not the merge tool; merge.json a merged point's record
#: (design 22 P4), whatever its merger.
CONTRACT_WORDS = {"merge", ".merge", "merge.json", "exec ", "--merge"}   # exec: also the shell's (a cluster job's last line); --merge: runs' queues (V486)


def test_the_core_names_no_tool():
    """V60: everything the runner knows about a tool is in its folder. No core module names a
    tool folder, or a provider, in a string (a dict key, a comparison, an argv): the rule is a gate."""
    names = {p.parent.name for p in ENV.glob("*/tool.toml")} | {p.parent.name for p in ENV.glob("*/provider.py")}
    found = []
    for name, path in runner_modules().items():
        if name in PLOT_DOMAIN:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                words = set(re.findall(r"[a-z0-9]+", node.value))
                hit = {n for n in names if node.value == n or node.value.startswith(n + "_") or f"{n}_" in node.value
                       or (n in words and len(node.value) < 40 and not node.value.startswith(("\"", " ")))}
                if hit and node.value not in CONTRACT_WORDS and "\n" not in node.value:
                    found.append(f"{name}:{node.lineno}: {node.value!r}")
    assert not found, "tool names in the core:\n  " + "\n  ".join(found)


STATS = REPO / "framework" / "stats"


def test_the_stats_package_imports_only_numpy_the_standard_library_and_runner_errors():
    """framework/stats computes and never draws: no plotting library, no other runner module (the analyses' writer
    `runner.fileio`'s atomic write aside); scipy and statsmodels only inside a function (round 44 P1), never at a
    module's top; pandas only beside statsmodels, as the frame its formulas read."""
    allowed_runner = {"errors", "fileio"}
    violations = []
    for path in sorted(STATS.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)) and not getattr(node, "level", 0):
                tops = [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import) else \
                    [(node.module or "").split(".")[0]]
                violations += [f"{path.name} imports {t} at its top" for t in tops if t in ("scipy", "statsmodels", "pandas")]
        imported = {a.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for a in node.names}
        refused = ("matplotlib", "ROOT", "yoda", "rivet", *(() if "statsmodels" in imported else ("pandas",)))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
                if names[0] == "runner":
                    target = node.module.split(".")[1:2] or [a.name for a in node.names]
                    if not set(target) <= allowed_runner:
                        violations.append(f"{path.name} imports runner.{target}")
            for name in names:
                if name in refused:
                    violations.append(f"{path.name} imports {name}")
    assert not violations, "\n".join(violations)


DOCUMENTS = REPO / "framework" / "documents"


def test_the_documents_package_imports_the_standard_library_jinja2_numpy_stats_and_runner_errors_only():
    """framework/documents is of stats' standing (round 43 P1.1, D1): the standard library, jinja2, numpy, stats, and of the
    runner its errors and atomic writes alone; never plot, matplotlib or another runner module."""
    allowed = {"jinja2", "numpy", "stats", "runner", "documents", "__future__"} | set(sys.stdlib_module_names)
    violations = []
    for path in sorted(DOCUMENTS.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
                if node.module == "runner":
                    names = [f"runner.{a.name}" for a in node.names]
            for name in names:
                top = name.split(".")[0]
                if top not in allowed:
                    violations.append(f"{path.relative_to(DOCUMENTS)} imports {name}")
                elif top == "runner" and name.split(".")[1:2] not in (["errors"], ["fileio"]):
                    violations.append(f"{path.relative_to(DOCUMENTS)} imports {name}")
    assert not violations, "\n".join(violations)


def test_runner_modules_import_stats_only_inside_functions():
    """numpy stays out of the runner core: a runner module imports stats inside a function, except statstable, which re-exports
    stats.table, a module that itself imports only the standard library at module level."""
    violations = []
    for path in sorted(RUNNER.glob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:         # module level only
            for sub in ast.walk(node) if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else ():
                if isinstance(sub, ast.ImportFrom) and (sub.module or "").split(".")[0] == "stats" and sub.level == 0:
                    if not (path.stem == "statstable" and sub.module == "stats.table"):
                        violations.append(f"{path.name}:{sub.lineno}")
                if isinstance(sub, ast.Import) and any(a.name.split(".")[0] == "stats" for a in sub.names):
                    violations.append(f"{path.name}:{sub.lineno}")
    assert not violations, "stats imported at module level in: " + ", ".join(violations)


def test_the_stats_table_imports_only_the_standard_library_at_module_level():
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    found = []
    for node in ast.parse((STATS / "table.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Import):
            found += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.append((node.module or "").split(".")[0])
    assert set(found) <= stdlib, sorted(set(found) - stdlib)


ENGINE = REPO / "framework" / "plot" / "engine"


def test_the_engine_imports_numpy_yoda_and_runner_errors_and_never_draws():
    """Round 23 P1: framework/plot/engine computes a page's numbers for any backend: the standard library, numpy, yoda
    (read inside its loader), runner.errors and runner.hepfiles, its own modules, and iminuit (fit.py's minimiser, read
    inside `fit.fit`: round 31's Q11); never matplotlib or ROOT."""
    allowed = {"numpy", "yoda", "runner", "iminuit"} | set(sys.stdlib_module_names)
    violations = []
    for path in sorted(ENGINE.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [(a.name, a.name.split(".")[0]) for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [(node.module, node.module.split(".")[0])]
            else:
                continue
            for full, top in names:
                if top not in allowed or (top == "runner" and full not in ("runner.errors", "runner.hepfiles")):
                    violations.append(f"{path.name} imports {full}")
    assert not violations, "\n".join(violations)


DRAW = REPO / "framework" / "draw"


def test_the_draw_package_imports_only_the_standard_library_and_runner_rank_zero():
    """Round 41 (W3): framework/draw schedules and never draws: the standard library, runner.errors, runner.plugins and
    runner.fileio, and its own modules, at module level; nothing else."""
    allowed_runner = {"errors", "plugins", "fileio"}
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    violations = []
    for path in sorted(DRAW.glob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Import):
                found = [(a.name, a.name.split(".")[0]) for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                found = [(f"{node.module}.{a.name}", node.module.split(".")[0]) for a in node.names]
            else:
                continue
            for full, top in found:
                if top == "runner":
                    if full.split(".")[1] not in allowed_runner:
                        violations.append(f"{path.name} imports {full}")
                elif top not in stdlib:
                    violations.append(f"{path.name} imports {full}")
    assert not violations, "\n".join(violations)


def test_only_the_draw_pool_names_a_process_pool():
    """Round 41 § Never: one pool a command, draw/pool.py's; no other module under framework/ makes its own."""
    found = []
    for path in sorted((REPO / "framework").rglob("*.py")):
        if path == DRAW / "pool.py":
            continue
        text = path.read_text(encoding="utf-8")
        found += [f"{path.relative_to(REPO)}: {word}" for word in ("ProcessPoolExecutor", "multiprocessing") if word in text]
    assert not found, "\n".join(found)
