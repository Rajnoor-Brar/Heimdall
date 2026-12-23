"""Round 65 P10d3: `core/cli/INVENTORY.toml` holds every command and flag of today's CLI, each carried, renamed or
refused (Q4 a), and the new tree to it: what the tree has is inventoried, what is carried is in the tree, and what is
renamed or refused is refused by the command line, naming its new spelling or its reason."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tomllib

import pytest

from core.cli import groups, parse
from core.primitives.errors import HeimdallError
from conftest import REPO

INVENTORY = tomllib.loads((REPO / "framework" / "core" / "cli" / "INVENTORY.toml").read_text(encoding="utf-8"))


def tree() -> dict[str, set[str]]:
    """Each command of the parser tree (`heimdall` the top level) and its flags, each by its longest spelling."""
    out: dict[str, set[str]] = {}

    def walk(p: argparse.ArgumentParser, name: str) -> None:
        mine = out.setdefault(name, set())
        for action in p._actions:
            if isinstance(action, argparse._SubParsersAction):
                for sub, built in action.choices.items():
                    walk(built, sub)
            elif action.option_strings and action.dest != "help":
                mine.add(max(action.option_strings, key=len))

    walk(parse.parser(), "heimdall")
    return out


def entries(kind: str) -> list[tuple[str, str, str]]:
    """(command, flag, what the inventory says) of every flag whose entry starts with `kind`."""
    return [(command, flag, said) for command, table in INVENTORY.items() for flag, said in table.get("flags", {}).items()
            if said.startswith(kind)]


def test_each_entry_is_carried_renamed_or_refused():
    for command, table in INVENTORY.items():
        assert table["command"] == "carried", command
        for flag, said in table.get("flags", {}).items():
            assert said == "carried" or said.startswith(("carried: ", "renamed: ", "refused: ")), (command, flag, said)


def test_the_tree_has_no_command_or_flag_the_inventory_misses():
    for command, flags in tree().items():
        assert command in INVENTORY, f"the command {command} is in no inventory entry"
        known = set(INVENTORY[command].get("flags", {})) | set(INVENTORY[command].get("new", {}))
        assert not flags - known, f"{command}: {sorted(flags - known)} not inventoried"


def test_what_is_carried_or_new_is_in_the_tree():
    found = tree()
    assert set(INVENTORY) == set(found)
    for command, table in INVENTORY.items():
        kept = {f for f, said in table.get("flags", {}).items() if said.startswith("carried")} | set(table.get("new", {}))
        assert not kept - found[command], f"{command}: {sorted(kept - found[command])} carried, not in the tree"


def test_what_is_renamed_or_refused_is_not_in_the_tree():
    found = tree()
    for command, flag, _ in entries("renamed: ") + entries("refused: "):
        assert flag not in found[command], (command, flag)


def _spelled(command: str) -> list[str]:
    return [groups.GROUP_OF[command], command] if command in groups.GROUP_OF else [command]


@pytest.mark.parametrize(("command", "flag", "said"), entries("refused: "), ids=lambda v: str(v)[:24])
def test_a_refused_flag_is_refused_naming_its_reason(command, flag, said):
    with pytest.raises(HeimdallError) as refused:
        parse.parse([*_spelled(command), flag])
    assert said.removeprefix("refused: ") in refused.value.message
    assert groups.spelled(command) in refused.value.message


@pytest.mark.parametrize(("command", "flag", "said"), entries("renamed: "), ids=lambda v: str(v)[:24])
def test_a_renamed_flag_is_refused_naming_its_new_spelling(command, flag, said):
    with pytest.raises(HeimdallError) as refused:
        parse.parse([*_spelled(command), flag])
    assert f"is {said.removeprefix('renamed: ')} now" in refused.value.message


def _heimdall3(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(REPO / "framework" / "bin" / "heimdall"), *args], capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PY3": sys.executable, "COLUMNS": "200"})


def test_a_refusal_through_heimdall3_exits_2_with_its_line():
    done = _heimdall3("run", "jets", "--queue")
    assert done.returncode == 2, done.stderr
    assert "heimdall run --queue: the machine's run registry and local queue are not built yet" in done.stderr


def test_help_lists_every_command_of_the_tree():
    done = _heimdall3("help")
    assert done.returncode == 0, done.stderr
    for command in set(INVENTORY) - {"heimdall", *groups.GROUP_OF}:
        assert re.search(rf"^ +{re.escape(command)} ", done.stdout, re.M), command
    for group, names in groups.GROUPS.items():
        said = _heimdall3("help", group).stdout
        assert all(re.search(rf"^ +{re.escape(name)} ", said, re.M) for name in names), group
