"""Heimdall in the user's shell: the block it keeps in ~/.bashrc and ~/.zshrc (rank 0).

The block defines `gjallarhorn`, which loads Heimdall's environment (gjallarhorn.sh) and, given a title, goes
to that work dir (`heimdall utils recognise` records them in <Himinbjorg>/workdirs.toml), and `bifrost`, the
environment's packages (framework/bin/bifrost), reachable before the environment is loaded. In bash,
gjallarhorn sources gjallarhorn.sh into the shell itself; in zsh, which cannot hold the environment (it is
bash), it opens launch.sh's bash. The block sits between two marker lines: written again in place, taken out
whole, the rest of the file left as it was. recipes/engine/build_stack.py writes it at the end of a build (unless
shell_rc = false) and loads this file by its path, so it uses the standard library only; `bifrost --shell
install|remove` writes or removes it.

On a host whose stack is an image's (param: no stack of its own, round 48), the block's `gjallarhorn` opens the
image's gjallarhorn shell through the shim instead, and there is no `bifrost` (the image is read-only); the shim's
`--install-shim DIR --shell` writes it, running this file as a script.
"""

from __future__ import annotations

import os
import shlex
from pathlib import Path

BEGIN = "# >>> Heimdall >>>"
END = "# <<< Heimdall <<<"
DEFAULT_MACHINE = "~/Himinbjorg"
#: The titles' headers in workdirs.toml (["<title>"]), for the shells' completion.
TITLES = r"""sed -n 's/^\["\(.*\)"\]$/\1/p'"""


def block(shell: str, heimdall: Path, machine: Path, shim: Path | None = None) -> str:
    """The block for `shell` ("bash" or "zsh"): `gjallarhorn` and `bifrost` for the checkout `heimdall` and the
    Himinbjorg `machine` (named in it only when it is not the default); with `shim`, an image host's (image_block)."""
    if shim is not None:
        return image_block(shell, machine, shim)
    machine = Path(machine).expanduser().resolve()
    own = machine != Path(DEFAULT_MACHINE).expanduser().resolve()
    registry = shlex.quote(str(machine / "workdirs.toml"))
    lines = [BEGIN,
             "# Written by Heimdall (bifrost --shell install; --shell remove takes it out). `gjallarhorn` loads",
             "# Heimdall's environment; `gjallarhorn <title>` also goes to that work dir (heimdall utils recognise --list",
             "# shows them). `bifrost` adds packages to the environment (bifrost --help)."]
    bifrost = shlex.quote(str(heimdall / "framework" / "bin" / "bifrost"))
    if shell == "bash":
        export = f"export HIMINBJORG={shlex.quote(str(machine))}; " if own else ""
        env = f"HIMINBJORG={shlex.quote(str(machine))} " if own else ""
        launch = shlex.quote(str(heimdall / "launch.sh"))
        lines += [f"gjallarhorn() {{ if [ \"${{1-}}\" = --image ]; then {env}{launch} --gjallarhorn \"$@\"; "
                  f"else {export}source {shlex.quote(str(heimdall / 'gjallarhorn.sh'))} \"$@\"; fi; }}",
                  f"_gjallarhorn_titles() {{ {TITLES} {registry} 2>/dev/null; }}",
                  "complete -W '$(_gjallarhorn_titles)' gjallarhorn",
                  f"bifrost() {{ {env}{bifrost} \"$@\"; }}"]
    elif shell == "zsh":
        env = f"HIMINBJORG={shlex.quote(str(machine))} " if own else ""
        lines += [f"gjallarhorn() {{ {env}{shlex.quote(str(heimdall / 'launch.sh'))} --gjallarhorn \"$@\"; }}",
                  f"_gjallarhorn() {{ compadd -- ${{(f)\"$({TITLES} {registry} 2>/dev/null)\"}}; }}",
                  "(( $+functions[compdef] )) && compdef _gjallarhorn gjallarhorn",
                  f"bifrost() {{ {env}{bifrost} \"$@\"; }}"]
    else:
        raise ValueError(f"no block for the shell {shell!r}")
    return "\n".join([*lines, END]) + "\n"


#: A title's folder in workdirs.toml: the `path` line under its ["<title>"] header ($1, the title).
TITLE_PATH = ("awk -v t=\"[\\\"$1\\\"]\" '$0 == t {f = 1; next} /^\\[/ {f = 0} "
              "f && /^path = / {sub(/^path = \"/, \"\"); sub(/\"$/, \"\"); print; exit}'")


def image_block(shell: str, machine: Path, shim: Path) -> str:
    """An image host's block: `gjallarhorn [title]` runs the shim's `--raw --gjallarhorn` (an interactive shell in the
    image, Slurm's commands served while it is open) in the title's work dir, in a subshell so this shell stays where
    it was; inside that shell, where ~/.bashrc is read again, it is the image's own gjallarhorn.sh."""
    if shell not in ("bash", "zsh"):
        raise ValueError(f"no block for the shell {shell!r}")
    registry = shlex.quote(str(Path(machine).expanduser().resolve() / "workdirs.toml"))
    run = f"{shlex.quote(str(shim))} --raw --gjallarhorn"
    lines = [BEGIN,
             "# Written by Heimdall (the shim's --install-shim --shell): this host's stack is an image's. `gjallarhorn`",
             "# opens a shell in it; `gjallarhorn <title>` in that work dir (heimdall utils recognise --list shows them).",
             "gjallarhorn() {",
             '    if [ -n "${HIMINBJORG_IMAGE-}" ]; then source /opt/heimdall/gjallarhorn.sh "$@"; return; fi   # in the image',
             f"    if [ $# -eq 0 ]; then {run}; return; fi",
             f"    local where; where=$({TITLE_PATH} {registry} 2>/dev/null)",
             "    [ -n \"$where\" ] || { echo \"gjallarhorn: no work dir titled '$1' (heimdall utils recognise --list)\" >&2; return 1; }",
             f'    (cd "$where" && {run})',
             "}"]
    if shell == "bash":
        lines += [f"_gjallarhorn_titles() {{ {TITLES} {registry} 2>/dev/null; }}",
                  "complete -W '$(_gjallarhorn_titles)' gjallarhorn"]
    else:
        lines += [f"_gjallarhorn() {{ compadd -- ${{(f)\"$({TITLES} {registry} 2>/dev/null)\"}}; }}",
                  "(( $+functions[compdef] )) && compdef _gjallarhorn gjallarhorn"]
    return "\n".join([*lines, END]) + "\n"


def rc_files(home: Path, login_shell: str) -> list[tuple[str, Path]]:
    """Which files get the block: ~/.bashrc when the login shell is bash or the file is there, ~/.zshrc when
    it is zsh or that file is there."""
    name = Path(login_shell or "").name
    return [(shell, file) for shell, file in (("bash", home / ".bashrc"), ("zsh", home / ".zshrc"))
            if name == shell or file.exists()]


def current(text: str) -> str | None:
    """The block in a file's text, its marker lines included; None when there is none."""
    start = text.find(BEGIN)
    if start < 0 or (start and text[start - 1] != "\n"):
        return None
    end = text.find(END, start)
    if end < 0:
        return None
    end += len(END)
    return text[start:end + 1] if text[end:end + 1] == "\n" else text[start:end]


def _write(rc: Path, text: str) -> None:
    """The file written whole, in place of the old (a symlinked rc keeps its link: its target is written)."""
    target = rc.resolve() if rc.is_symlink() else rc
    mode = target.stat().st_mode & 0o777 if target.exists() else 0o644
    temporary = target.with_name(f".{target.name}.heimdall")
    temporary.write_text(text, encoding="utf-8")
    os.chmod(temporary, mode)
    temporary.replace(target)


def status(rc: Path, text: str) -> str:
    """"installed" (this block), "another" (a block for another checkout or Himinbjorg) or "absent"."""
    found = current(rc.read_text(encoding="utf-8")) if rc.is_file() else None
    return "absent" if found is None else "installed" if found == text else "another"


def install(rc: Path, text: str, replace: bool = True) -> str:
    """Put the block into `rc`: "written" (it had none), "replaced", "unchanged", or "another" (a different
    block left in place, with replace=False)."""
    old = rc.read_text(encoding="utf-8") if rc.is_file() else ""
    found = current(old)
    if found == text:
        return "unchanged"
    if found is not None and not replace:
        return "another"
    if found is None:
        new = old + ("\n" if old and not old.endswith("\n") else "") + ("\n" if old.strip() else "") + text
    else:
        new = old.replace(found, text, 1)
    _write(rc, new)
    return "written" if found is None else "replaced"


def remove(rc: Path) -> bool:
    """Take the block out of `rc`, with the blank line put before it; False when it had none."""
    old = rc.read_text(encoding="utf-8") if rc.is_file() else ""
    found = current(old)
    if found is None:
        return False
    start = old.index(found)
    before = old[:start]
    if before.endswith("\n\n"):
        before = before[:-1]
    _write(rc, before + old[start + len(found):])
    return True


if __name__ == "__main__":                     # an image host's block, from the shim's --install-shim --shell
    import sys
    if len(sys.argv) != 4 or sys.argv[1] != "image":
        sys.exit("usage: shellrc.py image MACHINE SHIM")
    for name, file in rc_files(Path.home(), os.environ.get("SHELL", "")):
        print(f"{file}: gjallarhorn {install(file, block(name, Path(), Path(sys.argv[2]), shim=Path(sys.argv[3])))}")
