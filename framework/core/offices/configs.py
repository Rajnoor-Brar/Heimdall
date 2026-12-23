"""`heimdall show` (rank 4, V74; today's `runner/house.py`, split, round 65 P10d2): a work dir's configurations,
which import which, and the tools none uses; the reports' recipes' line is added by the command (`reports` is a rank
above). `mark`'s lines are `core/cli/rec.py`'s (round 64).

doc:everyday. Nothing here runs a tool.
"""

from __future__ import annotations

import tomllib

from core.errand import config as configmod
from core.errand import config_chain
from core.errand import config_imports
from core.primitives.errors import HeimdallError
from core.primitives.paths import configs_root


# ── heimdall show ─────────────────────────────────────────────────────────────────────────────────────

def importers() -> dict[str, list[str]]:
    """Every config another one imports ([config] or [file] import), with the configs that import it:
    <A>/<E> → [<A>/<E>, …]."""
    root = configs_root()
    out: dict[str, list[str]] = {}
    for path in sorted(root.glob("*/*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        given = (data.get("file") or data.get("config") or {}).get("import", [])
        for entry in given if isinstance(given, list) else [given]:
            name = entry.get("from") if isinstance(entry, dict) else entry
            if not isinstance(name, str):
                continue
            name = name.removesuffix(".toml")
            full = name if "/" in name else f"{path.parent.name}/{name}"
            out.setdefault(full, []).append(str(path.relative_to(root).with_suffix("")))
    return out


def unused_tools(errand) -> list[str]:
    """This file's own tool tables that no configuration runs (tools, pre, post, an @quantity's choice)
    or names in generate_cards: likely left over (an import's spare tables are its own business)."""
    used: set[str] = set()
    for configuration in errand.configurations.values():
        for groups in (configuration.chain, configuration.pre, configuration.post):
            for group in groups:
                for entry in group:
                    if entry.startswith("@") and entry[1:] in errand.quantities:
                        used |= {t for v in errand.quantities[entry[1:]].values for t in config_chain.fragment_tags(v)}
                    used.add(entry)
        used |= {entry.partition(":")[0] for entry in configuration.generate_cards}
    return [f"[tools.{tag}] is defined but no configuration runs it or names it in generate_cards"
            for tag in errand.tools if tag not in used and f"tools.{tag}" not in errand.included]


def config_names(assignment: str | None = None) -> list[str]:
    """Every configs/<folder>/<E>.toml that has an [errand], as <folder>/<E>; one with [run] too (the names
    before the Assignment/Errand names), so that reading it says what rewrites it."""
    root = configs_root()
    names = []
    for path in sorted(root.glob(f"{assignment or '*'}/*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            has_run = "errand" in data or "run" in data
        except (OSError, tomllib.TOMLDecodeError):
            has_run = True                                   # a broken file is listed, and says so
        if has_run:
            names.append(str(path.relative_to(root).with_suffix("")))
    return names


def assignments_near(name: str) -> str | None:
    """The assignment folder of configs/ a mistyped `name` means, as a hint; None when none is near."""
    from core.primitives.errors import did_you_mean
    return did_you_mean(name, sorted(p.name for p in configs_root().iterdir() if p.is_dir()) if configs_root().is_dir() else [])


#: `heimdall show --json`'s keys: a row a configuration (a config that does not load: its `config` and `error` alone).
LS_COLUMNS = [("config", "config"), ("assignment", "assignment"), ("run", "run"), ("sweep_runs", "sweep_runs"),
              ("configuration", "configuration"), ("runs", "runs"), ("about", "about"), ("error", "error")]


def ls_rows(assignment: str | None = None) -> list[dict]:
    """Each config's configurations, a row each: the config (configs/<folder>/<E>), its assignment, its run's name, whether it runs several (sweep_runs), the configuration,
    whether a plain `heimdall run` runs it (`runs`), its description (or title); a config that does not load, its error."""
    names = config_names(assignment)
    if not names:
        raise HeimdallError(f"no errand file under {configs_root() / (assignment or '')}", hint="a config has an [errand] table")
    rows = []
    for name in names:
        try:
            errand = configmod.load(name)
        except HeimdallError as error:
            rows.append({"config": name, "error": error.message})
            continue
        swept = set(errand.runs(None)) if errand.sweep_runs else {errand.raw.get("errand", {}).get("configuration")}
        for key, configuration in errand.configurations.items():
            rows.append({"config": name, "assignment": errand.assignment, "run": config_imports.shown_name(errand),
                         "sweep_runs": bool(errand.sweep_runs),
                         "configuration": key, "runs": key in swept,
                         "about": configuration.description or (configuration.title if configuration.title != key else "")})
    return rows


def ls(assignment: str | None = None) -> list[str]:
    """Each config, then each configuration: its title and description, and whether a sweep runs it (`*`)."""
    lines, config = [], None
    for row in ls_rows(assignment):
        if "error" in row:
            lines.append(f"{row['config']}   (does not load: {row['error']})")
            continue
        if row["config"] != config:
            config = row["config"]
            elsewhere = row["assignment"] != config.split("/", 1)[0]       # an assignment other than its folder
            lines.append(f"{config}   run {row['run']}" + (f"   assignment {row['assignment']}" if elsewhere else "")
                         + ("   sweep_runs" if row["sweep_runs"] else ""))
        lines.append(f"  {'*' if row['runs'] else ' '} {row['configuration']:16s} {row['about']}")
    return lines                    # the reports' recipes' line (V207) is the command's: reports sit above offices
