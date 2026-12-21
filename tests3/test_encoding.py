"""Every subprocess read as text names its encoding (code.md: a YODA read resets LC_ALL to C, so the locale's default
is not UTF-8 there). Walked by AST, since a call's `encoding=` may be on its next line."""

from __future__ import annotations

import ast

from support import REPO

CALLS = {"run", "Popen", "check_output", "check_call", "call"}


def _named(call: ast.Call) -> str | None:
    func = call.func
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "subprocess":
        return func.attr if func.attr in CALLS else None
    return None


def _true(call: ast.Call, key: str) -> bool:
    return any(k.arg == key and isinstance(k.value, ast.Constant) and k.value.value is True for k in call.keywords)


def unnamed() -> list[str]:
    bad = []
    for path in sorted((REPO / "framework3").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _named(node):
                text = _true(node, "text") or _true(node, "universal_newlines")
                if text and not any(k.arg == "encoding" for k in node.keywords):
                    bad.append(f"{path.relative_to(REPO)}:{node.lineno} subprocess.{_named(node)}")
    return bad


def test_every_subprocess_read_as_text_names_its_encoding():
    assert unnamed() == []


def test_the_walk_finds_a_call_whose_encoding_is_missing_and_not_one_on_its_next_line(tmp_path):
    good = ast.parse('subprocess.run(["x"], text=True,\n               encoding="utf-8")').body[0].value
    bad = ast.parse('subprocess.check_output(["x"], text=True)').body[0].value
    assert _named(good) == "run" and any(k.arg == "encoding" for k in good.keywords)
    assert _named(bad) == "check_output" and _true(bad, "text") and not any(k.arg == "encoding" for k in bad.keywords)
