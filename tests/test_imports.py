"""Import guards carried from tests/runner/test_imports.py (round 65 P10d5).

Import-linter holds the new ranks. These independent guards hold tool boundaries,
external dependencies and lazy numerical imports, which its rank contracts do not test.
"""

from __future__ import annotations

import ast
import re
import sys

from conftest import REPO
from runner import KEPT, PLUGINS_MAY_IMPORT

TREE = REPO / "framework"
RUNNER = TREE / "core"
ENV = TREE / "standard" / "tools"
STATS = TREE / "stats"
DOCUMENTS = TREE / "documents"
ENGINE = TREE / "painter" / "engine"
DRAW = TREE / "painter" / "draw"


def runner_modules():
    return {str(p.relative_to(RUNNER)): p for p in RUNNER.rglob("*.py")}


def absolute_imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            yield from (f"{node.module}.{a.name}" for a in node.names)


def allowed_core(name, modules):
    return any(name == m or name.startswith(m + ".") for m in modules)


def test_plugins_import_only_the_allowed_modules():
    allowed = PLUGINS_MAY_IMPORT
    tools = {p.parent.name for p in ENV.glob("*/tool.toml")}
    violations = []
    for path in sorted([*ENV.glob("*/*.py"), *TREE.glob("painter/*/backend.py")]):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for name in absolute_imports(tree):
            if name.startswith("runner."):
                if name.split(".")[1] not in KEPT or KEPT[name.split(".")[1]] not in allowed:
                    violations.append(f"{path}: {name}")
            elif name.startswith("core.") and not allowed_core(name, allowed):
                violations.append(f"{path}: {name}")
            if name.split(".")[0] in tools and name.split(".")[1:2] in (["render"], ["backend"], ["provider"]):
                violations.append(f"{path}: imports another tool plugin: {name}")
    assert not violations, "\n".join(violations)


# Format readers know their formats; costs.py names only its benchmark fixtures.
PLOT_DOMAIN = {"primitives/hepfiles.py", "primitives/formats.py", "logging/costs.py"}
CONTRACT_WORDS = {"merge", ".merge", "/merge", "merge.json", "exec ", "--merge"}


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


def test_the_stats_package_imports_only_numpy_the_standard_library_and_runner_errors():
    """framework/stats computes and never draws: no plotting library, no other runner module (the analyses' writer
    `core.primitives.fileio`'s atomic write aside); scipy and statsmodels only inside a function (round 44 P1), never at a
    module's top; pandas only beside statsmodels, as the frame its formulas read."""
    allowed_runner = {"core.primitives.errors", "core.primitives.fileio"}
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
                if names[0] == "core":
                    target = [node.module] if node.module != "core.primitives" else [f"core.primitives.{a.name}" for a in node.names]
                    if not all(allowed_core(n, allowed_runner) for n in target):
                        violations.append(f"{path.name} imports {target}")
            for name in names:
                if name in refused:
                    violations.append(f"{path.name} imports {name}")
    assert not violations, "\n".join(violations)


def test_the_documents_package_imports_the_standard_library_jinja2_numpy_stats_and_runner_errors_only():
    """framework/documents is of stats' standing (round 43 P1.1, D1): the standard library, jinja2, numpy, stats, and of the
    runner its errors and atomic writes alone; never plot, matplotlib or another runner module."""
    allowed = {"jinja2", "numpy", "stats", "core", "documents", "__future__"} | set(sys.stdlib_module_names)
    violations = []
    for path in sorted(DOCUMENTS.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
                if node.module in ("core", "core.primitives"):
                    names = [f"{node.module}.{a.name}" for a in node.names]
            for name in names:
                top = name.split(".")[0]
                if top not in allowed:
                    violations.append(f"{path.relative_to(DOCUMENTS)} imports {name}")
                elif top == "core" and not allowed_core(name, {"core.primitives.errors", "core.primitives.fileio"}):
                    violations.append(f"{path.relative_to(DOCUMENTS)} imports {name}")
    assert not violations, "\n".join(violations)


def test_runner_modules_import_stats_only_inside_functions():
    """The core keeps numerical dependencies lazy; plots/statstable separately re-exports the stdlib-only table."""
    violations = []
    for path in sorted(RUNNER.rglob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:         # module level only
            for sub in ast.walk(node) if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else ():
                if isinstance(sub, ast.ImportFrom) and (sub.module or "").split(".")[0] == "stats" and sub.level == 0:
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


def test_the_engine_imports_numpy_yoda_and_runner_errors_and_never_draws():
    """Round 23 P1: framework/plot/engine computes a page's numbers for any backend: the standard library, numpy, yoda
    (read inside its loader), core.primitives.errors and core.primitives.hepfiles, its own modules, and iminuit (fit.py's minimiser, read
    inside `fit.fit`: round 31's Q11); never matplotlib or ROOT."""
    allowed = {"numpy", "yoda", "core", "painter", "iminuit"} | set(sys.stdlib_module_names)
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
                if top not in allowed or (top == "painter" and not full.startswith("painter.engine")) or (top == "core" and not allowed_core(full, {"core.primitives.errors", "core.primitives.hepfiles"})):
                    violations.append(f"{path.name} imports {full}")
    assert not violations, "\n".join(violations)


def test_the_draw_package_imports_only_the_standard_library_and_runner_rank_zero():
    """Round 41 (W3): framework/draw schedules and never draws: the standard library, core.primitives.errors, core.primitives.plugins and
    core.primitives.fileio, and its own modules, at module level; nothing else."""
    allowed_runner = {"core.primitives.errors", "core.primitives.plugins", "core.primitives.fileio"}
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
                if top == "core":
                    if not allowed_core(full, allowed_runner):
                        violations.append(f"{path.name} imports {full}")
                elif top not in stdlib and not full.startswith("painter.draw."):
                    violations.append(f"{path.name} imports {full}")
    assert not violations, "\n".join(violations)


def test_only_the_draw_pool_names_a_process_pool():
    """One drawing pool per command; design 31 adds the foreman's worker processes, and round 67.1 (V753) those `heimdall
    check` plans in, which draw nothing."""
    found = []
    for path in sorted(TREE.rglob("*.py")):
        if path in {DRAW / "pool.py", RUNNER / "execution" / "foreman.py", RUNNER / "cli" / "check.py"}:
            continue
        text = path.read_text(encoding="utf-8")
        found += [f"{path.relative_to(REPO)}: {word}" for word in ("ProcessPoolExecutor", "multiprocessing") if word in text]
    assert not found, "\n".join(found)
