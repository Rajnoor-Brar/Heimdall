"""Tool folders (rank 2), doc:tool-contract: the nearest <name>/ on the search path (a work dir's tools/, the machine
root's tools/, Heimdall's standard/tools/; paths.tool_chains), laid over the one it extends (`folders`, `folder_of`), their
listing (`folder_rows`) and `heimdall tools new` (`new_folder`). This module never names one."""

from __future__ import annotations

import fnmatch
import json
import re
import tomllib
from pathlib import Path

from core.primitives.errors import HeimdallError, did_you_mean
from core.primitives.paths import heimdall_root, tool_chains
from .tools_packages import Folder, package_states


FOLDER_SECTIONS = {
    "tool": {"category", "executable", "streamable", "status", "consumes_events", "produces_events", "config_file",
             "config_always", "template", "packages", "core_weight", "doing"},
    "card": {"style", "ext", "comment", "bools", "seed", "seed_parallel", "seed_range", "line", "footer",
             "drop", "trailing", "drop_inside_braces", "repeatable", "owned", "inert", "order", "gravity", "group",
             "directives", "refused", "reads"},
    "command": {"argv", "env", "cwd", "display", "loads"},
    "options": None,                                      # free: the schema of tool-specific keys
    "outputs": {"products", "event_count", "sidecar", "written", "deal", "combines"},
    "context": {"values", "products"},                    # what the point's context file gives of it (doc:connections)
    "identity": {"files", "version"},
    "prepare": {"argv", "marker", "ignore", "key"},
    "checks": {"info_dirs", "info_dirs_command", "files", "card", "filled"},
    "copies": {"merge"},
    "shard": None,                                        # its shards' handler and each mode's options: _check_shard
    "render": None,                                       # free: data for the folder's render.py (V61)
    "beams": {"slots"},                                   # the card's fixed beam slots (V62)
    "diagnose": {"exits", "card", "ext", "quote", "timeout", "program"},   # run again after these exits, to say why (V203)
}


CARD_STYLES = ("append", "none", "render")
MERGER = "merger"                                         # the category of a folder that merges shard products (design 22)
SHARD_MODES = ("append", "stack")                         # a [shard]'s modes: replicas' statistics add, or sub-processes'


_FOLDERS: tuple[dict, dict[str, Folder]] | None = None     # (the chains they were made from, the folders)


def _spec(path: Path) -> dict:
    """One tool.toml, checked: its sections and their keys; `extends` the only key outside a section."""
    where = str(path.relative_to(heimdall_root())) if path.is_relative_to(heimdall_root()) else str(path)
    try:
        spec = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise HeimdallError(f"not valid TOML: {error}", where=where)
    if "shard" in spec and "copies" not in spec and "merge" in spec["shard"] and "handler" not in spec["shard"]:
        raise HeimdallError("a tool folder's [shard] merge is now [copies]; the old name is no longer read", where=where,
                            hint="rename the table [shard] to [copies]: forge/rewrites/old_names.py does")
    if "leading" in spec.get("card", {}):
        raise HeimdallError("a tool folder's [card] leading is now [card.gravity]; the old name is no longer read", where=where,
                            hint='give each key an integer, the lowest first: [card.gravity], then "Tune:pp" = -100')
    for section, table in spec.items():
        if section == "extends":
            continue
        if section not in FOLDER_SECTIONS:
            raise HeimdallError(f"unknown section [{section}] in a tool folder", where=where,
                           hint=did_you_mean(section, [*FOLDER_SECTIONS, "extends"]))
        allowed = FOLDER_SECTIONS[section]
        if allowed is not None:
            for key in table:
                if key not in allowed:
                    raise HeimdallError(f"unknown key [{section}].{key}", where=where,
                                   hint=did_you_mean(key, allowed))
    _check_shard(spec.get("shard"), where)
    named = spec.get("tool", {}).get("packages", [])
    if not isinstance(named, list) or not all(isinstance(n, str) for n in named):
        raise HeimdallError("[tool].packages is a list of recipe names (the packages it runs)", where=where)
    return spec


def _check_shard(shard: dict | None, where: str) -> None:
    """A producing tool's [shard] (design 22 P2): `handler`, a folder's name, and each mode it allows a table of the
    handler's options it sets, with `args`, more arguments, appended. A mode left out is refused for the tool."""
    if shard is None:
        return
    if not isinstance(shard.get("handler"), str) or not shard["handler"]:
        raise HeimdallError("[shard] handler names the merger folder that merges this tool's shard products",
                            where=where, hint='[shard]\nhandler = "merge"')
    for key, table in shard.items():
        if key == "handler":
            continue
        if key not in SHARD_MODES:
            raise HeimdallError(f"unknown key [shard].{key}: a mode is {' or '.join(SHARD_MODES)}", where=where,
                                hint=did_you_mean(key, ["handler", *SHARD_MODES]))
        if not isinstance(table, dict):
            raise HeimdallError(f"[shard].{key} is a table of the handler's options it sets: {key} = {{ equivalent = true }}",
                                where=where)
        args = table.get("args", [])
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            raise HeimdallError(f"[shard].{key}.args is a list of arguments, appended to the handler's", where=where)
    if not any(mode in shard for mode in SHARD_MODES):
        raise HeimdallError(f"[shard] allows no mode: give {' or '.join(SHARD_MODES)}, each a table (may be empty)",
                            where=where, hint="append = {}")


def _check_handlers(found: dict[str, Folder]) -> None:
    """Every [shard] handler a merger folder, each mode's options the handler's (design 22 P2)."""
    for name, folder in found.items():
        shard = folder.spec.get("shard")
        if not shard:
            continue
        where = f"{folder.dir}/tool.toml [shard]"
        handler = found.get(shard["handler"])
        if handler is None:
            raise HeimdallError(f"[shard] handler = \"{shard['handler']}\" is no tool folder", where=where,
                                hint=did_you_mean(shard["handler"], [n for n, f in found.items()
                                                                     if f.get("tool", "category") == MERGER]))
        if handler.get("tool", "category") != MERGER:
            raise HeimdallError(f"[shard] handler = \"{handler.name}\" is a folder of category "
                                f"\"{handler.get('tool', 'category', '')}\", not a {MERGER}", where=where,
                                hint=f"a handler's tool.toml says [tool] category = \"{MERGER}\"")
        options = handler.spec.get("options", {})
        for mode in SHARD_MODES:
            for key in shard.get(mode, {}):
                if key != "args" and key not in options:
                    raise HeimdallError(f"[shard].{mode} sets {key}, which {handler.name} has no option for", where=where,
                                        hint=did_you_mean(key, options) or f"{handler.name}'s options: "
                                        + (", ".join(options) or "none") + "; more arguments go in args")


def _laid(base: dict, over: dict) -> dict:
    """A nearer folder's tool.toml over the one it extends: tables merge key by key, anything else replaces."""
    out = dict(base)
    for key, value in over.items():
        out[key] = _laid(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def folders() -> dict[str, Folder]:
    """Every tool folder on the search path (paths.tool_chains), checked; one that extends another is laid
    over it. Its name is the `tool = "<name>"` a tool table gives."""
    global _FOLDERS
    chains = tool_chains()
    if _FOLDERS is None or _FOLDERS[0] is not chains:
        found = {}
        for name, chain in chains.items():
            spec: dict = {}
            for _, folder in reversed(chain):
                if (folder / "tool.toml").is_file():
                    spec = _laid(spec, _spec(folder / "tool.toml"))
            if not spec:
                continue                                  # a folder of plugins or mappings only (lhapdf, figures …)
            spec.pop("extends", None)
            style = spec.get("card", {}).get("style", "none")
            if style not in CARD_STYLES:
                raise HeimdallError(f"[card].style must be one of {', '.join(CARD_STYLES)}", where=str(chain[0][1]))
            _check_inert(spec.get("card", {}), style, str(chain[0][1]))
            _check_gravity(spec.get("card", {}), f"{chain[0][1]}/tool.toml [card.gravity]")
            _check_lines(spec.get("card", {}), f"{chain[0][1]}/tool.toml [card]")
            _check_read(spec.get("card", {}), style, f"{chain[0][1]}/tool.toml [card]")
            found[name] = Folder(name, chain[0][1], spec, chain[0][0], tuple(chain))
        _check_handlers(found)
        _FOLDERS = (chains, found)
    return _FOLDERS[1]


def _check_inert(card: dict, style: str, where: str) -> None:
    """`[card] inert` (doc:tool-contract): the append style's alone, since the runner parses no other card; and no key
    the runner owns, which it sets."""
    patterns = card.get("inert", [])
    if not patterns:
        return
    if style != "append":
        raise HeimdallError(f"[card].inert is the append style's, and this folder's style is {style}: the runner parses "
                            "no other card", where=where, hint="leave inert out, or the inert keys stay in the identity")
    norm = lambda key: "".join(key.split()).lower()
    if both := [k for k in card.get("owned", []) if any(fnmatch.fnmatchcase(norm(k), norm(p)) for p in patterns)]:
        raise HeimdallError(f"[card] {', '.join(both)} {'is' if len(both) == 1 else 'are'} both owned and inert: the "
                            "runner sets an owned key", where=where, hint="narrow inert's patterns")


def _check_gravity(card: dict, where: str) -> None:
    """`[card.gravity]` (doc:tool-contract): an integer a setting."""
    given = card.get("gravity", {})
    if not isinstance(given, dict):
        raise HeimdallError("[card.gravity] is a table: a setting = an integer", where=where, hint='"Tune:pp" = -100')
    for key, value in given.items():
        if not isinstance(value, int) or isinstance(value, bool):
            raise HeimdallError(f"the gravity of {key} is {value!r}, not an integer", where=where,
                                hint="0 is where a setting stands when it has none: lower comes earlier, higher later")


def _check_lines(card: dict, where: str) -> None:
    """`[card] refused`, the lines a card may not have, and `reads`, the settings that read a file (doc:tool-contract)."""
    refused = card.get("refused", [])
    if not isinstance(refused, list) or not all(isinstance(r, dict) and set(r) == {"pattern", "why", "hint"}
                                                and all(isinstance(v, str) for v in r.values()) for r in refused):
        raise HeimdallError("[card] refused is a list of tables, each with pattern, why and hint", where=where)
    for rule in refused:
        try:
            re.compile(rule["pattern"])
        except re.error as error:
            raise HeimdallError(f"[card] refused: '{rule['pattern']}' is not a regular expression: {error}", where=where) from None
    reads = card.get("reads", {})
    if not isinstance(reads, dict) or not all(isinstance(own, list) and own and all(isinstance(o, str) for o in own)
                                              for own in reads.values()):
        raise HeimdallError("[card] reads is a table: a setting = the list of places its tool's own files are in", where=where,
                            hint='reads = { include = ["tunes/", "setups/"] }')


def _check_read(card: dict, style: str, where: str) -> None:
    """A key of `[card]` that this style or order never reads (doc:tool-contract): it would look obeyed."""
    order = card.get("order", "sequential")
    for key in ("refused", "reads", "group"):
        if key in card and style != "append":
            raise HeimdallError(f"[card] {key} is the append style's, and this folder's style is {style}: the runner parses "
                                "no other card", where=where, hint=f"leave {key} out")
        if key in card and key != "refused" and order != "free":
            raise HeimdallError(f"[card] {key} is a free card's, and this folder's order is {order}", where=where,
                                hint=f"leave {key} out: a script's lines keep their order")
    if "gravity" in card and style == "none":
        raise HeimdallError("[card.gravity] orders a card's lines, and this folder has no card", where=where, hint="leave it out")


#: `heimdall tools`' columns, and its --json keys: `packages` a table of each package's state.
FOLDER_COLUMNS = [("tool", "tool"), ("from", "from"), ("category", "category"), ("status", "status"),
                  ("packages", "packages"), ("folder", "folder")]


def folder_rows() -> list[dict]:
    """`heimdall tools`: every tool folder, a row each: where the nearest comes from and what it extends, what it is,
    its packages' states, its folder."""
    known = folders()
    rows = []
    for name in sorted(known):
        folder = known[name]
        named = folder.get("tool", "packages", [])
        rows.append({"tool": name, "from": folder.origin + "".join(f", extends {d.name} ({o})" for o, d in folder.chain[1:]),
                     "category": folder.get("tool", "category", ""), "status": folder.get("tool", "status", ""),
                     "packages": package_states(named), "folder": str(folder.dir)})
    return rows


def folder_lines(name: str) -> list[str]:
    """`heimdall tools <name>`: one folder: where it is and what it extends, what it runs, its options (with
    their docs) and what the context file gives of it."""
    known = folders()
    if name not in known:
        raise HeimdallError(f"no tool folder '{name}'", hint=did_you_mean(name, known) or "heimdall tools lists them")
    folder = known[name]
    lines = [f"{name}: {folder.get('tool', 'category', '')}, from {folder.origin}"
             + (" (a template: heimdall tools new <name> --from " + name + " copies it)" if folder.get("tool", "template") else ""),
             *(f"  folder   {d}  ({o})" for o, d in folder.chain or (("", folder.dir),)),
             "  runs     " + (folder.get("tool", "executable") or "the table's executable"),
             "  packages " + (", ".join(f"{n}: {s}" for n, s in package_states(folder.get("tool", "packages", [])).items())
                              or "- (none named: [tool] packages)"),
             f"  argv     {' '.join(folder.get('command', 'argv', ['{exe}']))}"]
    if folder.get("card", "style", "none") != "none":
        lines.append(f"  card     {folder.get('card', 'ext', '')} ({folder.get('card', 'style')})")
    for key, rule in folder.spec.get("options", {}).items():
        lines.append(f"  option   {key} ({rule.get('kind', 'any')}{', required' if rule.get('required') else ''})"
                     + (f": {rule['doc']}" if rule.get("doc") else ""))
    context = folder.spec.get("context", {})
    gives = ["card", "card_parts"] if folder.get("card", "style", "none") != "none" else []
    gives += ["config"] if folder.get("tool", "config_file") else []
    gives += list(context.get("values", {}))
    lines.append(f"  context  {', '.join(gives) or '-'}" + "".join(f"; product {p} (\"{name}:{p}\" in generate_cards)"
                                                                 for p in context.get("products", {})))
    return lines


def new_folder(name: str, source: str, packages: list[str] | None = None, runs: str = "") -> Path:
    """`heimdall tools new <name> --from <tool> [--package <recipe>…] [--runs <command>]`: <work>/tools/<name>/
    tool.toml. From a template folder ([tool] template = true: exec, module) a copy, to make a tool of your own;
    from any other tool a folder that extends it, its tool.toml below as comments, so the keys you change
    override it and the rest stays Heimdall's. `packages` and `runs` fill [tool] packages and executable."""
    unknown = [n for n, s in package_states(packages or []).items() if s == "unknown"]
    if unknown:
        raise HeimdallError(f"no recipe {', '.join(unknown)}", where="heimdall tools new --package",
                       hint="python3 recipes/engine/build_stack.py --list; your own go in Himinbjorg's recipes.toml")
    from core.primitives.paths import find_work
    work = find_work()
    if work is None:
        raise HeimdallError("heimdall tools new makes a folder in a work dir's tools/: not inside a work dir",
                       hint="cd into one (heimdall where --work)")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise HeimdallError(f"'{name}' is not a tool name: lower case letters, digits and _", where="heimdall tools new")
    known = folders()
    if source not in known:
        raise HeimdallError(f"no tool folder '{source}' to start from", hint=did_you_mean(source, known) or "heimdall tools lists them")
    target = work / "tools" / name
    if target.exists():
        raise HeimdallError(f"{target} exists already", hint="edit it, or remove it first")
    origin = known[source]
    text = (origin.find("tool.toml") or origin.dir / "tool.toml").read_text(encoding="utf-8")
    target.mkdir(parents=True)
    if origin.get("tool", "template"):                              # [tool] template = true: copied whole
        body = (f"# tools/{name}/tool.toml — a tool of this work dir, made from Heimdall's {source} folder (heimdall tools new).\n"
                f"# Tables use it as tool = \"{name}\"; give it [options], a [card], a [context] … (doc:tool-contract).\n\n"
                + "\n".join(line for line in text.splitlines() if not line.startswith(f"# framework/standard/tools/{source}/"))
                + "\n")
    else:
        body = (f"# tools/{name}/tool.toml — this work dir's {source}, laid over Heimdall's (heimdall tools new): the keys here\n"
                f"# win, the rest is {source}'s (doc:tool-contract). Its tool.toml, for reference:\n#\n"
                + "".join(f"#   {line}\n" if line else "#\n" for line in text.splitlines())
                + f"\nextends = \"{source}\"\n")
    filled = ([f"executable = {json.dumps(runs)}"] if runs else []) + \
             ([f"packages = [{', '.join(json.dumps(n) for n in packages)}]   # the recipes it runs"] if packages else [])
    if filled:                                                     # under [tool], or a [tool] of its own
        lines = body.splitlines()
        at = next((i for i, line in enumerate(lines) if line.strip() == "[tool]"), None)
        if at is None:
            lines += ["", "[tool]", *filled]
        else:
            lines[at + 1:at + 1] = filled
        body = "\n".join(lines) + "\n"
    (target / "tool.toml").write_text(body, encoding="utf-8")
    from core.primitives.paths import reset
    reset()
    return target


def folder_of(tool) -> Folder:
    known = folders()
    if tool.uses not in known:
        raise HeimdallError(f"tool = \"{tool.uses}\" is no tool folder", where=f"[tools.{tool.tag}]",
                       hint=did_you_mean(tool.uses, known) or f"tool folders (heimdall tools): {', '.join(known)}")
    return known[tool.uses]
