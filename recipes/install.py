#!/usr/bin/env python3
"""recipes/install.py — one job: the installer's questions, its summary, and the answers saved into Himinbjorg's
machine.toml ([install], [settings], a release pinned); the build itself is build_stack.py's, run after (doc:live-recipes).
./install.sh finds the Python and runs this.

    python3 recipes/install.py                  # the questions, a summary, then b(uild), d(ry run), s(ave) or q(uit)
    python3 recipes/install.py --yes            # the saved answers, nothing asked: the build
    python3 recipes/install.py --ask            # the questions again, the saved answers as their defaults
    python3 recipes/install.py --answers FILE   # another machine.toml's [install], [settings] and releases
    python3 recipes/install.py machine=PATH cores=8 root.release=6.42   # build_stack.py's words, over the answers
    python3 recipes/install.py --yes packages=@lab   # a scripted call: that set, nothing asked, the answers kept
    python3 recipes/install.py --dry-run        # the saved answers' build as a bash script; nothing written

A rerun of a Himinbjorg with saved answers asks nothing: it shows the summary, then b, d, s or q (--yes: b). With no
terminal, only --yes runs. Standard library only, as build_stack.py.
"""

from __future__ import annotations

import difflib
import os
import platform
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_stack as bs                                           # noqa: E402
import machine_toml                                                # noqa: E402
import recipe as recipes                                           # noqa: E402

COLOUR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
ANSI = re.compile(r"\033\[[0-9;]*m")
#: The toolkit a first install offers.
DEFAULT_KIT = "primary"
#: What the base and the downloads take besides the packages, in GB (the base: about 2; the archives: about 6).
BASE_GB, DOWNLOADS_GB = 2, 6


def paint(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if COLOUR else text


def B(t): return paint("1", t)
def DIM(t): return paint("2", t)
def OK(t): return paint("32", t)
def WARN(t): return paint("33", t)
def BAD(t): return paint("31", t)
def ACC(t): return paint("36", t)


def pad(text: str, width: int) -> str:
    return text + " " * max(0, width - len(ANSI.sub("", text)))


def rule(title: str, step: str = "") -> None:
    width = min(shutil.get_terminal_size((100, 30)).columns, 110)
    head = f"── {step + '  ' if step else ''}{title} "
    print()
    print(B(head + "─" * max(0, width - len(head))))


def mark(status: str) -> str:
    return {"proven": OK("proven"), "new": WARN("new"), "broken": BAD("broken")}.get(status, status)


class Asker:
    """The questions' one way in: `ask`, input() or a test's script, each answer stripped, Enter the default."""

    def __init__(self, ask):
        self.ask = ask

    def __call__(self, prompt: str, default: str = "") -> str:
        shown = f" [{ACC(default)}]" if default != "" else ""
        try:
            answer = self.ask(f"  {prompt}{shown}: ").strip()
        except EOFError:
            print()
            answer = ""
        return answer or default


# ── the answers ─────────────────────────────────────────────────────────────────────────────────

def saved_answers(file: Path) -> dict:
    """A machine.toml's answers: [install], [settings], and each [packages.<name>] release."""
    data = bs.read(file) if file.is_file() else {}
    return {"install": data.get("install", {}), "settings": data.get("settings", {}),
            "releases": {n: str(t["release"]) for n, t in data.get("packages", {}).items()
                         if isinstance(t, dict) and "release" in t}}


def defaults(root: Path, saved: dict, s: dict) -> dict:
    """The answers before any question: the saved ones, else the settings' (machine.toml laid) and @primary."""
    install, settings = saved["install"], saved["settings"]
    return {"himinbjorg": root, "downloads": str(settings.get("downloads", "")),
            "toolkit": str(install.get("toolkit", DEFAULT_KIT)), "tools": list(install.get("tools", [])),
            "from": str(install.get("from", "source")), "releases": dict(saved["releases"]),
            "cores": int(settings.get("cores", s["cores"])), "root_cores": int(settings.get("root_cores", s["root_cores"])),
            "graphics": str(settings.get("graphics", s["graphics"])).upper()}


def default_release(name: str, packages: dict) -> str:
    recipe = bs.shipped().get(name, {})
    return str(recipe.get("default") or recipe.get("release") or packages.get(name, {}).get("release", ""))


def releases_of(name: str, packages: dict) -> list[tuple[str, str]]:
    """A recipe's releases, (release, status), its default first."""
    recipe = bs.shipped().get(name, {})
    if isinstance(recipe.get("releases"), dict):
        default = default_release(name, packages)
        listed = sorted(recipe["releases"], key=recipes.key)
        return [(v, str(recipe["releases"][v].get("status", "proven"))) for v in [default, *(r for r in listed if r != default)]]
    release = packages.get(name, {}).get("release")
    return [(str(release), "proven")] if release else [("—", "")]


def engine_words(a: dict, words: list[str], ready: list[str] = (), trying: bool = False) -> list[str]:
    """The answers as build_stack.py's words; the command line's after them (they win)."""
    out = [f"machine={a['himinbjorg']}"]
    if a["downloads"]:
        out.append(f"downloads={a['downloads']}")
    out.append("packages=" + " ".join(([f"@{a['toolkit']}"] if a["toolkit"] else []) + list(a["tools"])))
    out += [f"{n}.release={v}" for n, v in a["releases"].items()]
    out += [f"cores={a['cores']}", f"root_cores={a['root_cores']}", f"graphics={a['graphics']}"]
    out += [f"{n}.from=conda-forge" for n in ready]
    return out + list(words) + (["--try"] if trying else [])


def resolved(a: dict, words: list[str], trying: bool):
    """The engine's view of the answers: (its words, settings, recipes, context, order, added). Ready-made: each
    package of the run whose recipe names a conda-forge package."""
    argv = engine_words(a, words, (), trying)
    _, s, packages = bs.options(argv)
    c = bs.context(s)
    order, added = bs.plan(s, packages, c)
    if a["from"] == "conda-forge":
        ready = [n for n in order if packages[n].get("conda")]
        argv = engine_words(a, words, ready, trying)
        _, s, packages = bs.options(argv)
        c = bs.context(s)
        order, added = bs.plan(s, packages, c)
    return argv, s, packages, c, order, added


# ── the questions ───────────────────────────────────────────────────────────────────────────────

def header(s: dict) -> None:
    host = s["_host"]
    pixi = bs.read(bs.BASE_FILE).get("pixi", {}).get("release", "?")
    version = host.get("compiler_version", "").split("-")[0]
    compiler = (f"{host['compiler']} {version} (the base's)" if version else
                f"{host['compiler']} {s['base_gcc'] if host['compiler'] == 'gcc' else ''} (the base's, made by the first build)")
    print(B("Heimdall's installer"))
    print(f"  host       {platform.system()} {platform.release()} {host['arch']}, {os.cpu_count() or 1} CPUs, "
          f"{bs.ram_kb() // 2**20} GB")
    print(f"  base       conda-forge, through pixi {pixi} · compiler {re.sub(' +', ' ', compiler)}")
    print(f"  Python     {sys.version.split()[0]} (runs the installer only; the stack gets its own)")


def where(a: dict, ask: Asker) -> None:
    rule("where it goes", "1/4")
    print(DIM("  Himinbjorg holds the base, the stack, the apps and the runs; several checkouts may share it."))
    print(DIM("  It is always a folder named Himinbjorg: say where to put it."))
    default = str(Path(a["himinbjorg"]).parent).replace(str(Path.home()), "~", 1)
    while True:
        parent = Path(os.path.expanduser(ask("put Himinbjorg in", default))).resolve()
        if parent.name == "Himinbjorg":                            # Himinbjorg itself: its parent
            parent = parent.parent
            print(DIM(f"    (that is Himinbjorg itself: put in {parent})"))
        if parent.is_dir() and os.access(parent, os.W_OK):
            break
        print(f"    {BAD(f'{parent}: ' + ('no such folder' if not parent.is_dir() else 'not writable'))}")
    a["himinbjorg"] = parent / "Himinbjorg"
    print(f"    → {B(str(a['himinbjorg']))}   {shutil.disk_usage(parent).free / 2**30:.0f} GB free there")
    print(f"    {WARN('exists')}: what is built there is kept; a package builds only if its recipe changed"
          if a["himinbjorg"].is_dir() else "    new: made when the build starts")
    shown = a["downloads"] or str(a["himinbjorg"] / "forge" / "downloads")
    answer = os.path.expanduser(ask(f"downloads (about {DOWNLOADS_GB} GB, kept across rebuilds)", shown))
    a["downloads"] = "" if Path(answer) == a["himinbjorg"] / "forge" / "downloads" else answer


def picks(text: str, rows: list[str]) -> tuple[list[str], list[str]]:
    """Numbers, ranges and names: the names picked, and the words that are none of those."""
    picked, unknown = [], []
    for word in (w for w in re.split(r"[,\s]+", text.strip()) if w):
        if re.fullmatch(r"\d+-\d+", word):
            first, last = (int(n) for n in word.split("-"))
            picked += [rows[i - 1] for i in range(first, last + 1) if 1 <= i <= len(rows)]
        elif word.isdigit():
            (picked.append(rows[int(word) - 1]) if 1 <= int(word) <= len(rows) else unknown.append(f"#{word}"))
        elif word in rows:
            picked.append(word)
        else:
            unknown.append(word)
    return list(dict.fromkeys(picked)), unknown


def tool_table(packages: dict) -> list[str]:
    rows = [n for n, p in packages.items() if p.get("kind") != "external"]
    print(f"  {pad(DIM('#'), 3)}  {pad(B('tool'), 15)} {pad(B('default'), 19)} {pad(B('also'), 28)} "
          f"{pad(B('group'), 6)} {B('ready-made')}")
    for i, name in enumerate(rows, 1):
        (default, status), *others = releases_of(name, packages)
        also = ", ".join(f"{r} ({st})" for r, st in others) or "—"
        print(f"  {i:>3}  {name:<15} {default:<10} {pad(mark(status), 8)} {also:<28} "
              f"{packages[name].get('group') or '—':<6} {'yes' if packages[name].get('conda') else '—'}")
    return rows


def what(a: dict, ask: Asker, s: dict, packages: dict, words: list[str], trying: bool) -> None:
    rule("what to build", "2/4")
    print("  a  a toolkit           a named set, with its own changes to the recipes")
    print("  t  tools               ticked from the list; what each needs comes with it")
    print("  b  both                a toolkit, then tools added to it")
    while (mode := ask("a, t or b", "b" if a["toolkit"] and a["tools"] else "t" if a["tools"] else "a").lower()[:1]) \
            not in ("a", "t", "b"):
        print(f"    {BAD('a, t or b')}")
    files = bs.kit_files(Path(a["himinbjorg"]))
    kits = sorted(files, key=lambda k: (k != "standard", k))
    if mode in ("a", "b"):
        print()
        for i, kit in enumerate(kits, 1):
            print(f"  {i:>3}  {pad(ACC('@' + kit), 24)} {bs.kit_load(files[kit][0]).get('description', '')}")
        current = a["toolkit"] if a["toolkit"] in kits else DEFAULT_KIT if DEFAULT_KIT in kits else kits[0]
        while True:
            word = ask("toolkit (number or name)", str(kits.index(current) + 1)).lstrip("@")
            kit = kits[int(word) - 1] if word.isdigit() and 1 <= int(word) <= len(kits) else word
            if kit in kits:
                a["toolkit"] = kit
                break
            near = difflib.get_close_matches(kit, kits, n=3)
            print(f"    {BAD(f'no toolkit {kit!r}')}" + (f"; did you mean {', '.join('@' + n for n in near)}?" if near else ""))
    else:
        a["toolkit"] = ""
    if mode in ("t", "b"):
        print()
        rows = tool_table(packages)
        print(DIM("  numbers, ranges or names: 7 9-11 sherpa"))
        while True:
            picked, unknown = picks(ask("tools", " ".join(a["tools"])), rows)
            for word in unknown:
                if word.startswith("#"):
                    print(f"    {BAD(f'no tool {word}')} (1 to {len(rows)})")
                    continue
                near = difflib.get_close_matches(word, rows, n=3, cutoff=0.5)
                print(f"    {BAD(f'no recipe {word!r}')}" + (f"; did you mean {', '.join(near)}?" if near else "")
                      + DIM("  (your own: Himinbjorg's recipes.toml)"))
            if not unknown and (picked or a["toolkit"]):
                break
            if not unknown:
                print(DIM("    pick at least one"))
        a["tools"] = picked
    else:
        a["tools"] = []
    _, s, packages, _, order, added = resolved(a, words, trying)
    if added:
        print(f"    {DIM('needed by those, added:')} {', '.join(added)}")
    ready = [n for n in order if packages[n].get("conda")]
    print()
    print(f"  {len(ready)} of {len(order)} exist ready-made on conda-forge: minutes instead of hours, but not patched by Heimdall")
    print(DIM("  (FastJet's SISCone patch, for one; and what they need must be ready-made too)"))
    a["from"] = "conda-forge" if ask("take them ready-made? y/n", "y" if a["from"] == "conda-forge" else "n"
                                     ).lower().startswith("y") else "source"
    several = [n for n in order if len(releases_of(n, packages)) > 1]
    if not several:
        return
    print()
    print("  These have more than one release; the default is the proven one:")
    for name in several:
        now = a["releases"].get(name, default_release(name, packages))
        print(f"    {name:<14} " + "  ".join((B(r) if r == now else r) + f" {mark(st)}" for r, st in releases_of(name, packages)))
    print(DIM("  name=version to change one (root=6.42); a prefix takes the newest it matches"))
    while True:
        bad = False
        for word in ask("releases (Enter keeps these)", "").split():
            name, _, asked = word.partition("=")
            listed = [r for r, _ in releases_of(name, packages)] if name in packages else []
            if name not in order or not asked:
                print(f"    {BAD(f'{name} is not in this run' if name not in order else f'{name}=<version>')}")
                bad = True
                continue
            try:
                taken, _, note = recipes.pick(name, asked, listed, trying)
            except recipes.Refused as refusal:
                print(f"    {BAD(str(refusal))}")
                bad = True
                continue
            a["releases"][name] = taken
            if note:
                print(f"    {note}")
            if dict(releases_of(name, packages)).get(taken, "new") != "proven":
                print(f"    {WARN(f'{name} {taken} is new: no build has proven it yet')}")
        if not bad:
            return


def how(a: dict, ask: Asker) -> None:
    rule("how hard to work the machine", "3/4")
    idle = bs.idle_cpus()
    print(f"  cores: compilers at once; 0 takes the CPUs idle when it starts ({idle} now)")
    a["cores"] = number(ask, "cores", a["cores"])
    print(f"  root_cores: ROOT's and Rivet's, about 1.3 GB each; 0 gives "
          f"{max(1, min(a['cores'] or idle, bs.available_kb() // bs.COMPILER_KB))} here now")
    a["root_cores"] = number(ask, "root_cores", a["root_cores"])
    while (graphics := ask("graphics (ROOT's and Geant4's viewers) ON/OFF", a["graphics"]).upper()) not in ("ON", "OFF"):
        print(f"    {BAD('ON or OFF')}")
    a["graphics"] = graphics


def number(ask: Asker, prompt: str, now: int) -> int:
    while not (answer := ask(prompt, str(now))).isdigit():
        print(f"    {BAD('a count: 0 or more')}")
    return int(answer)


# ── the summary, the choice, the answers saved ──────────────────────────────────────────────────

def summary(a: dict, s: dict, packages: dict, order: list[str], added: list[str]) -> None:
    rule("what will happen", "4/4")
    print(f"  into {a['himinbjorg']}   downloads {a['downloads'] or Path(a['himinbjorg']) / 'forge' / 'downloads'}")
    chosen = " + ".join(filter(None, [f"@{a['toolkit']}" if a["toolkit"] else "", " ".join(a["tools"])]))
    print(f"  set  {chosen}   cores {a['cores']}, root_cores {a['root_cores']}, graphics {a['graphics']}")
    print()
    print(f"  {pad(B('package'), 14)} {pad(B('release'), 10)} {'':<8}  {pad(B('from'), 11)} {B('this host adds')}")
    gb = minutes = 0.0
    unknown = []
    for name in order:
        p = packages[name]
        said = s["_said"].get(name, {})
        ready = bs.ready_made(p)
        adds = "" if ready else "; ".join(x for x in said.get("adds", []) if x)
        status = p.get("status", "") or ("proven" if p.get("release") else "")
        print(f"  {name:<14} {str(p.get('release', '—')):<10} {pad(mark(status), 8)}  "
              f"{'conda-forge' if ready else 'source':<11} {DIM(adds or '—')}{DIM(' (needed)') if name in added else ''}")
        if p.get("gb") is None or p.get("minutes") is None:
            unknown.append(name)
        gb += float(p.get("gb") or 0)
        minutes += 0 if ready else float(p.get("minutes") or 0)
    print()
    least = "at least " if unknown else "about "
    hours = f"{least}{minutes / 60:.1f} h at full cores" if minutes else "time not known"
    print(f"  {least}{gb + BASE_GB:.0f} GB and {hours}, with the base"
          + (DIM(f"  ({len(unknown)} of {len(order)} recipes give no gb or minutes: not counted)") if unknown else ""))
    parent = Path(a["himinbjorg"]).parent
    if parent.is_dir():
        free = shutil.disk_usage(parent).free / 2**30
        if free < gb + BASE_GB + DOWNLOADS_GB:
            print(f"  {WARN(f'only {free:.0f} GB free in {parent}')}: the build, the base and the downloads want "
                  f"{least}{gb + BASE_GB + DOWNLOADS_GB:.0f}")
    new = [n for n in order if packages[n].get("status") == "new"]
    if new:
        print(f"  {WARN('new releases')} {', '.join(new)}: never proven by a build; a failure stops there and names its log")


def save(a: dict, packages: dict) -> Path:
    """The answers into Himinbjorg's machine.toml (written from the template when missing), its comments kept."""
    root = Path(a["himinbjorg"])
    file = root / "machine.toml"
    root.mkdir(parents=True, exist_ok=True)
    text = file.read_text(encoding="utf-8") if file.is_file() else (HERE / "machine.template.toml").read_text(encoding="utf-8")
    for key, value in (("toolkit", a["toolkit"]), ("tools", list(a["tools"])), ("from", a["from"])):
        text = machine_toml.set_value(text, "install", key, value)
    for key in ("cores", "root_cores", "graphics"):
        text = machine_toml.set_value(text, "settings", key, a[key])
    if a["downloads"]:
        text = machine_toml.set_value(text, "settings", "downloads", a["downloads"])
    for name, release in a["releases"].items():
        if release != default_release(name, packages):
            text = machine_toml.set_value(text, f"packages.{name}", "release", release)
    file.write_text(text, encoding="utf-8")
    return file


def build(argv: list[str]) -> None:
    """build_stack.py with the answers' words, in this process's place."""
    os.execv(sys.executable, [sys.executable, str(HERE / "build_stack.py"), *argv])


def refuse(message: str) -> int:
    print(f"install.py: {message}", file=sys.stderr)
    return 2


#: build_stack.py's options the installer passes on as they are (with a value: the second set).
ENGINE_FLAGS, ENGINE_OPTIONS = ("--resume", "--quick", "--rebuild-broken", "--rebuild-all", "--update-base"), \
    ("--rebuild", "--config", "--platform", "--arch")


def fold(a: dict, words: list[str]) -> list[str]:
    """The line's packages=… into the answers (a toolkit, then tools), so the summary is what is built; the words
    left go to the engine after the answers."""
    left = []
    for word in words:
        key, _, value = word.partition("=")
        if key == "packages":
            names = value.replace(",", " ").split()
            a["toolkit"] = next((n[1:] for n in names if n.startswith("@")), "")
            a["tools"] = [n for n in names if not n.startswith("@") or n[1:] != a["toolkit"]]
        else:
            left.append(word)
    return left


def main(argv: list[str], ask=None, run=build) -> int:
    """`ask`: the questions' answers (input() by default; a test's script); `run`: what takes the engine's words.
    `packages=…` on the line is a scripted call: with --yes it runs with no saved answers, and saves none."""
    flags = {"--yes": False, "--ask": False, "--try": False, "--dry-run": False}
    answers, words, passed, rest = None, [], [], list(argv)
    while rest:
        word = rest.pop(0)
        if word in ("-h", "--help"):
            print(__doc__.split("\n", 1)[1].rstrip())
            return 0
        if word == "-n":
            word = "--dry-run"
        if word in flags:
            flags[word] = True
        elif word in ENGINE_FLAGS:
            passed.append(word)
        elif word in ENGINE_OPTIONS:
            if not rest:
                return refuse(f"{word} takes a value")
            passed += [word, rest.pop(0)]
        elif word == "--answers":
            if not rest:
                return refuse("--answers takes a machine.toml")
            answers = Path(rest.pop(0)).expanduser()
            if not answers.is_file():
                return refuse(f"--answers {answers}: no such file")
        elif "=" in word:
            words.append(word)
        else:
            return refuse(f"unknown argument {word!r} (see --help)")
    machine = next((w.split("=", 1)[1] for w in reversed(words) if w.startswith("machine=")), "")
    root = bs.root_of(machine)
    words = [w for w in words if not w.startswith("machine=")]
    saved = saved_answers(answers or root / "machine.toml")
    scripted = any(w.startswith("packages=") for w in words)
    have = bool(saved["install"]) or scripted
    sure = flags["--yes"] or flags["--dry-run"]                   # nothing to choose: b, or d
    asking = not sure and (flags["--ask"] or not have) or sure and flags["--ask"]
    terminal = ask is not None or sys.stdin.isatty()
    if sure and not have:
        return refuse(f"--yes takes the saved answers, and {answers or root / 'machine.toml'} has no [install]: "
                      "answer the questions first (./install.sh, then s), or --answers FILE")
    if not terminal and (asking or not sure):
        return refuse("no terminal to ask on: --yes builds with the saved answers "
                      f"({root / 'machine.toml'}'s [install]), --answers FILE --yes with another's; "
                      "key=value words (cores=8, root.release=6.42) go to the build as they are")
    asker = Asker(ask or input)
    _, s, packages = bs.options([f"machine={root}", *words])
    a = defaults(root, saved, s)
    words = fold(a, words) + passed
    header(s)
    if asking:
        where(a, asker)
        _, s, packages = bs.options([f"machine={a['himinbjorg']}", *words])
        what(a, asker, s, packages, words, flags["--try"])
        how(a, asker)
    else:
        print()
        print(f"  {OK('saved answers')} in {answers or root / 'machine.toml'} [install]: nothing asked "
              f"{DIM('(--ask asks again)')}")
    argv, s, packages, _, order, added = resolved(a, words, flags["--try"])
    summary(a, s, packages, order, added)
    print()
    if sure:
        choice = "d" if flags["--dry-run"] else "b"
    else:
        print("  b  build      d  dry run (the whole build as a bash script)      s  save the answers only      q  quit")
        while (choice := asker("b, d, s or q", "d").lower()[:1]) not in ("b", "d", "s", "q"):
            print(f"    {BAD('b, d, s or q')}")
    if choice == "q":
        print("  nothing written")
        return 0
    if flags["--dry-run"] or sure and scripted:                  # a look, or the line's own set: the answers stay
        print(DIM("  (the saved answers are left as they are)"))
    else:
        file = save(a, packages)
        print(f"  {OK('saved')} in {file}" + (DIM("  (a rerun asks nothing; --ask asks again)") if choice == "s" else ""))
    if choice in ("b", "d"):
        sys.stdout.flush()
        run(argv + (["--dry-run"] if choice == "d" else []))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\n  stopped: nothing was written")
        sys.exit(130)
