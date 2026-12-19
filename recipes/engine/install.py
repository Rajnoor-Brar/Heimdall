#!/usr/bin/env python3
"""recipes/engine/install.py — one job: the installer's questions, its summary, and the answers saved into Himinbjorg's
machine.toml ([install], [settings], a release pinned); the build itself is build_stack.py's, run after, and an
image's is images.py's (doc:fresh-machine). ./install.sh finds the Python and runs this.

    python3 recipes/engine/install.py                  # the questions, a summary, then b(uild), d(ry run), s(ave) or q(uit)
    python3 recipes/engine/install.py --yes            # the saved answers, nothing asked: the build
    python3 recipes/engine/install.py --ask            # the questions again, the saved answers as their defaults
    python3 recipes/engine/install.py --answers FILE   # another machine.toml's [install], [settings] and releases
    python3 recipes/engine/install.py machine=PATH cores=8 root.release=6.42   # build_stack.py's words, over the answers
    python3 recipes/engine/install.py --yes packages=@lab   # a scripted call: that set, nothing asked, the answers kept
    python3 recipes/engine/install.py --dry-run        # the saved answers' build as a bash script; nothing written
    python3 recipes/engine/install.py --mode image --yes packages=core from=conda-forge [--name N] [--to FOLDER] [--use-here]
    python3 recipes/engine/install.py --mode from-image --image host:path/x.sif [--shim ~/bin] --yes

The first question is the mode: n native here, i build an image (the file alone, or used here too), f from an image
(a path, or host:path). An image runs on Linux of its own architecture: on a Mac, native only.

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
import images                                                      # noqa: E402
import machine_toml                                                # noqa: E402
import progress                                                    # noqa: E402
import recipe as recipes                                           # noqa: E402

COLOUR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
ANSI = re.compile(r"\033\[[0-9;]*m")
#: The toolkit a first install offers.
DEFAULT_KIT = "primary"
#: What the base and the downloads take besides the packages, in GB (the base: about 2; the archives: about 6).
BASE_GB, DOWNLOADS_GB = 2, 6
#: The modes, by the key that answers the first question.
MODES = {"n": "native", "i": "image", "f": "from-image"}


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
            "graphics": str(settings.get("graphics", s["graphics"])).upper(),
            "mode": str(install.get("mode", "native")), "name": str(install.get("name", "")),
            "image": str(install.get("image", "")), "here": bool(install.get("here", False)),
            "source": str(install.get("source", "")), "shim": str(install.get("shim", "~/bin")),
            "rc": install.get("rc"), "dirty": False}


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


def engine_words(a: dict, words: list[str], trying: bool = False) -> list[str]:
    """The answers as build_stack.py's words; the command line's after them (they win)."""
    out = [f"machine={a['himinbjorg']}"]
    if a["downloads"]:
        out.append(f"downloads={a['downloads']}")
    out.append("packages=" + " ".join(([f"@{a['toolkit']}"] if a["toolkit"] else []) + list(a["tools"])))
    out += [f"{n}.release={v}" for n, v in a["releases"].items()]
    out += [f"cores={a['cores']}", f"root_cores={a['root_cores']}", f"graphics={a['graphics']}"]
    if a["from"] == "conda-forge":
        out.append("from=conda-forge")                             # each recipe conda-forge carries (settings.toml)
    return out + list(words) + (["--try"] if trying else [])


def resolved(a: dict, words: list[str], trying: bool):
    """The engine's view of the answers: (its words, settings, recipes, context, order, added)."""
    argv = engine_words(a, words, trying)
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


def where(a: dict, ask: Asker, step: str = "1/4", downloads: bool = True) -> None:
    rule("where it goes", step)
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
    if not downloads:
        return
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


def what(a: dict, ask: Asker, s: dict, packages: dict, words: list[str], trying: bool, step: str = "2/4") -> None:
    rule("what to build", step)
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


def how(a: dict, ask: Asker, step: str = "3/4") -> None:
    rule("how hard to work the machine", step)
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
    if a["mode"] == "image":
        print(f"  an image  {a['image']}   for {images.arch()} Linux, {images.runtime() or BAD('no apptainer here')}"
              + ("" if not a["here"] else f"; then used here (Himinbjorg {a['himinbjorg']})"))
    else:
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
    parent = images.existing(Path(a["image"]).parent if a["mode"] == "image" else Path(a["himinbjorg"]).parent)
    if parent.is_dir():
        free = shutil.disk_usage(parent).free / 2**30
        if free < gb + BASE_GB + DOWNLOADS_GB:
            print(f"  {WARN(f'only {free:.0f} GB free in {parent}')}: the build, the base and the downloads want "
                  f"{least}{gb + BASE_GB + DOWNLOADS_GB:.0f}")
    new = [n for n in order if packages[n].get("status") == "new"]
    if new:
        print(f"  {WARN('new releases')} {', '.join(new)}: never proven by a build; a failure stops there and names its log")


#: Each mode's own keys in [install], after toolkit, tools and from.
MODE_KEYS = {"native": (), "image": ("name", "image", "here"), "from-image": ("image", "source", "shim", "rc")}


def with_answers(text: str, a: dict, packages: dict) -> str:
    """`text` (a machine.toml's) with the answers set, its comments kept: [install], the settings asked, releases."""
    for key, value in (("toolkit", a["toolkit"]), ("tools", list(a["tools"])), ("from", a["from"])):
        text = machine_toml.set_value(text, "install", key, value)
    if a["mode"] != "native" or re.search(r"(?m)^\s*mode\s*=", text):    # a mode saved before is changed back
        text = machine_toml.set_value(text, "install", "mode", a["mode"])
    for key in MODE_KEYS[a["mode"]]:
        text = machine_toml.set_value(text, "install", key, bool(a[key]) if key in ("here", "rc") else str(a[key]))
    for key in ("cores", "root_cores", "graphics"):
        text = machine_toml.set_value(text, "settings", key, a[key])
    if a["downloads"]:
        text = machine_toml.set_value(text, "settings", "downloads", a["downloads"])
    for name, release in a["releases"].items():
        if release != default_release(name, packages):
            text = machine_toml.set_value(text, f"packages.{name}", "release", release)
    return text


def save(a: dict, packages: dict) -> Path:
    """The answers into Himinbjorg's machine.toml (written from the template when missing), its comments kept."""
    root = Path(a["himinbjorg"])
    file = root / "machine.toml"
    root.mkdir(parents=True, exist_ok=True)
    text = file.read_text(encoding="utf-8") if file.is_file() else (HERE.parent / "config" / "machine.template.toml").read_text(encoding="utf-8")
    file.write_text(with_answers(text, a, packages), encoding="utf-8")
    return file


def image_answers(a: dict, packages: dict) -> str:
    """The answers an image is built from (/opt/answers.toml): native inside, no host's path in them."""
    return with_answers("# the answers this image was built from (recipes/engine/install.py, mode i)\n",
                        {**a, "mode": "native", "downloads": ""}, packages)


# ── the modes: native, an image built, an image taken ──────────────────────────────────────────

MAC_IMAGE = "an image runs on Linux of its own architecture; on a Mac, native"


def mode(a: dict, ask: Asker, mac: bool) -> None:
    """The first question: native here, build an image, or from an image."""
    rule("how it is installed")
    print("  n  native here         the stack built in a Himinbjorg on this machine")
    print("  i  build an image      an Apptainer image of Heimdall and its stack: the file alone, or used here too")
    print("  f  from an image       an image built elsewhere (a path, or host:path), run here through a shim")
    if mac:
        print(DIM(f"  ({MAC_IMAGE})"))
    keys = {v: k for k, v in MODES.items()}
    while True:
        key = ask("n, i or f", keys.get(a["mode"], "n")).lower()[:1]
        if key not in MODES:
            print(f"    {BAD('n, i or f')}")
        elif mac and key != "n":
            print(f"    {BAD(MAC_IMAGE)}")
        else:
            a["mode"] = MODES[key]
            return


def image_name(a: dict) -> str:
    return a["name"] or a["toolkit"] or "heimdall"


def image_file(a: dict, folder: str = "") -> str:
    """The image's file: <folder>/<name>.sif, the folder Himinbjorg's images/ unless given."""
    return str(Path(os.path.expanduser(folder or str(Path(a["himinbjorg"]) / "images"))).resolve() / f"{image_name(a)}.sif")


def image_step(a: dict, ask: Asker, step: str) -> None:
    """An image's own questions: its name; the file alone (where) or used here too (Himinbjorg's images/)."""
    rule("the image", step)
    print(DIM(f"  built for this machine's architecture, {images.arch()}: it runs on Linux of that architecture"))
    a["name"] = ask("its name", image_name(a))
    print("  f  just the file       written where you say; nothing else is made")
    print("  u  use it here too     into Himinbjorg's images/, then a shim runs it here")
    while (key := ask("f or u", "u" if a["here"] else "f").lower()[:1]) not in ("f", "u"):
        print(f"    {BAD('f or u')}")
    a["here"] = key == "u"
    if a["here"]:
        where(a, ask, step="", downloads=False)
        a["image"] = image_file(a)
        shim_questions(a, ask)
    else:
        folder = ask("write it in", str(Path(a["image"]).parent if a["image"] else Path(image_file(a)).parent))
        a["image"] = image_file(a, folder)
        print(f"    → {B(a['image'])}")


def shim_questions(a: dict, ask: Asker) -> None:
    a["shim"] = ask("the shim's folder (its `heimdall` runs the image)", a["shim"])
    a["rc"] = ask("gjallarhorn and bifrost in ~/.bashrc and ~/.zshrc (a marked block)? y/n",
                  "n" if a["rc"] is False else "y").lower().startswith("y")


def login_node(root: Path) -> bool:
    """A Slurm login node: [slurm] in Himinbjorg's machine.toml, and not inside a job."""
    file = root / "machine.toml"
    return bool(file.is_file() and "slurm" in bs.read(file) and not os.environ.get("SLURM_JOB_ID"))


def say_refused(refusal: images.Refused) -> None:
    print(f"  {BAD('✗')} {refusal}")
    if refusal.todo:
        print(f"    {DIM(refusal.todo)}")


def build_image(a: dict, packages: dict, words: list[str], ask: Asker, terminal: bool) -> int:
    """Preflight, then the image (a refusal names what to do); used here too when asked. 0, or 2 refused."""
    target = Path(a["image"])
    root = Path(a["himinbjorg"])
    problems = images.preflight(target, a["dirty"])
    if problems:
        print()
        for problem in problems:
            say_refused(problem)
        print(f"  {DIM('nothing was built; installing natively here needs none of these')}")
        return 2
    if login_node(root) and terminal and not ask("a login node: an image build takes hours. build here anyway? y/n",
                                                 "n").lower().startswith("y"):
        print(f"  as one Slurm job: ./install.sh --slurm --time 23:00:00 -- --yes   "
              f"{DIM('(the answers saved in ' + str(root / 'machine.toml') + ')')}")
        return 0
    chosen = " ".join(([f"@{a['toolkit']}"] if a["toolkit"] else []) + list(a["tools"]))
    stash = Path(a["downloads"]) if a["downloads"] else root / "forge" / "downloads"
    print()
    try:
        images.build(image_answers(a, packages), chosen, words, target, stash, a["dirty"], board=progress.Board())
    except images.Refused as refusal:
        say_refused(refusal)
        return 2
    print(f"  {OK('made')} {target}")
    return use_here(a, target) if a["here"] else 0


def use_here(a: dict, sif: Path) -> int:
    """An image in Himinbjorg's images/: checked, then its shim (and the rc block when asked)."""
    try:
        held = images.check(sif)
        print(f"  {OK('✓')} {sif.name}: revision {held.get('heimdall.revision', '?')}, "
              f"{held.get('heimdall.packages', '?')}, built {held.get('heimdall.built', '?')}, {held['heimdall.arch']}")
        images.install_shim(sif, Path(os.path.expanduser(a["shim"])), Path(a["himinbjorg"]), bool(a["rc"]))
    except images.Refused as refusal:
        say_refused(refusal)
        return 2
    return 0


def taken(a: dict, ask: Asker, asking: bool, sure: bool, scripted: bool, answers: Path | None, packages: dict) -> int:
    """From an image: where Himinbjorg goes, the source and the shim; checked before anything is written, then
    copied into Himinbjorg's images/ and its shim written. A rerun checks the image is there and the shim names it."""
    if asking:
        where(a, ask, step="1/3", downloads=False)
        rule("the image", "2/3")
        print(DIM("  a .sif here, or host:path (a Host of ~/.ssh/config): copied into Himinbjorg's images/"))
        while True:
            source = ask("the image", a["source"])
            if not source:
                continue
            if images.REGISTRY.match(source):
                print(f"    {BAD(f'{source}: a registry')}: an image comes from a file, here or on a host (doc:images)")
            elif not images.remote(source) and not Path(source).expanduser().is_file():
                print(f"    {BAD(f'no file {source}')}")
            else:
                a["source"] = source
                break
        shim_questions(a, ask)
    if not a["source"]:
        return refuse("from an image: --image SOURCE (a .sif, or host:path)")
    name = Path(a["source"].split(":", 1)[1] if images.remote(a["source"]) else a["source"]).name
    sif = Path(a["himinbjorg"]) / "images" / (name if name.endswith(".sif") else f"{name}.sif")
    a["image"] = str(sif)
    rule("what will happen", "3/3" if asking else "")
    print(f"  the image {a['source']}  →  {sif}")
    print(f"  its shim  {Path(os.path.expanduser(a['shim'])) / 'heimdall'}"
          + ("   gjallarhorn in the shell's rc" if a["rc"] else ""))
    there = sif.is_file() and not asking
    if there:
        print(f"  {DIM('already here: checked, not copied again (--ask asks again)')}")
    print()
    if sure:
        choice = "d" if a.get("dry") else "b"
    else:
        print("  b  take it      d  dry run (what would be done)      s  save the answers only      q  quit")
        while (choice := ask("b, d, s or q", "b").lower()[:1]) not in ("b", "d", "s", "q"):
            print(f"    {BAD('b, d, s or q')}")
    if choice == "q":
        print("  nothing written")
        return 0
    if choice == "d":
        print(f"  would check {a['source']} (its heimdall.arch against {images.arch()}), copy it to {sif}, and run "
              f"`{images.runtime() or 'apptainer'} run {sif} --install-shim {a['shim']}{' --shell' if a['rc'] else ''}`")
        return 0
    if choice == "b":
        try:
            if there:
                if images.shim_names(Path(os.path.expanduser(a["shim"])), sif):
                    images.check(sif)
                    print(f"  {OK('✓')} {sif} and its shim are in place")
                    return 0
            else:
                take(a["source"], sif)
        except images.Refused as refusal:
            say_refused(refusal)
            return 2
        if use_here(a, sif):
            return 2
        file = Path(a["himinbjorg"]) / "machine.toml"
        if not file.is_file():                                     # a Himinbjorg's own, whatever is saved in it
            file.write_text((HERE.parent / "config" / "machine.template.toml").read_text(encoding="utf-8"), encoding="utf-8")
    if not (sure and scripted):
        print(f"  {OK('saved')} in {save(a, packages)}")
    return 0


def take(source: str, sif: Path) -> None:
    """`source` checked (copied first beside where it goes, when on a host), then put at `sif`."""
    folder = images.existing(sif.parent)
    with images.tempfile.TemporaryDirectory(prefix=".heimdall-image-", dir=folder) as stage:
        local = Path(source).expanduser()
        if images.remote(source):
            local = Path(stage) / sif.name
            images.fetch(source, local)
        held = images.check(local)
        print(f"  {OK('✓')} {source}: built for {held['heimdall.arch']}")
        sif.parent.mkdir(parents=True, exist_ok=True)
        images.fetch(str(local), sif)


def settle(argv: list[str], pin: dict | None = None) -> str:
    """The Python the build runs on. Run on install.sh's throwaway pixi ($HEIMDALL_BOOTSTRAP_PIXI, ~/.pixi), the
    build sets pixi up in the chosen Himinbjorg, as the base's own: its archive into the downloads, the program into
    forge/pixi/, its Python's wrapper beside it; then ~/.pixi goes, when install.sh made it (its .heimdall-bootstrap
    mark), or only the wrapper install.sh wrote into someone's own. Else, and when its archive is not at hand (the
    engine fetches it), this process's Python."""
    home = os.environ.get("HEIMDALL_BOOTSTRAP_PIXI", "")
    if not home:
        return sys.executable
    _, s, _ = bs.options(argv)
    c = bs.context(s)
    pin = pin or bs.read(bs.BASE_FILE)["pixi"]
    release, target = pin["release"], c["pixi_target"]
    archive = Path(c["stash"], f"pixi-{release}-{target}.tar.gz")
    held = Path(os.environ.get("HEIMDALL_BOOTSTRAP_ARCHIVE", "") or "/nonexistent")
    if not archive.is_file() and held.is_file() and bs.sha256_of(held) == pin.get("sha256", {}).get(target):
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(held, archive)
    if not archive.is_file():
        return sys.executable
    binary = Path(c["pixi"])
    mark = binary.with_name(".release")
    if not (binary.is_file() and mark.is_file() and mark.read_text(encoding="utf-8").strip() == release):
        bs.place_pixi(archive, binary, release)
    wrapper = bs.pixi_python(c)
    if Path(home, ".heimdall-bootstrap").is_file():
        shutil.rmtree(home, ignore_errors=True)
        print(DIM(f"  pixi {release} set up in {binary.parent.parent}; {home}, the throwaway, removed"))
    else:
        Path(home, "bin", "heimdall-python").unlink(missing_ok=True)
        print(DIM(f"  pixi {release} set up in {binary.parent.parent}"))
    return str(wrapper)


def build(argv: list[str]) -> None:
    """build_stack.py with the answers' words, in this process's place: on Himinbjorg's own pixi, once the
    throwaway's is set up there (settle), unless a dry run."""
    python = sys.executable if "--dry-run" in argv else settle(argv)
    os.execv(python, [python, str(HERE / "build_stack.py"), *argv])


def refuse(message: str) -> int:
    print(f"install.py: {message}", file=sys.stderr)
    return 2


#: The modes' options, each with a value: what it takes.
MODE_OPTIONS = {"--mode": "native, image or from-image", "--name": "the image's name", "--to": "the image's folder",
                "--image": "an image: a .sif, or host:path", "--shim": "the shim's folder"}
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
        elif key == "from":
            a["from"] = value
        else:
            left.append(word)
    return left


def main(argv: list[str], ask=None, run=build) -> int:
    """`ask`: the questions' answers (input() by default; a test's script); `run`: what takes the engine's words.
    `packages=…` on the line is a scripted call: with --yes it runs with no saved answers, and saves none."""
    flags = {"--yes": False, "--ask": False, "--try": False, "--dry-run": False, "--use-here": False, "--dirty": False}
    given = {}                                                     # the modes' options: --mode, --name, …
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
        elif word in MODE_OPTIONS:
            if not rest:
                return refuse(f"{word} takes a value ({MODE_OPTIONS[word]})")
            given[word] = rest.pop(0)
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
    if given.get("--mode", "native") not in MODES.values():
        return refuse(f"--mode {given['--mode']}: {', '.join(MODES.values())}")
    scripted = any(w.startswith("packages=") for w in words) or given.get("--mode") == "from-image" and "--image" in given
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
    a.update({"mode": given.get("--mode", a["mode"]), "dirty": flags["--dirty"], "dry": flags["--dry-run"]})
    for option, key in (("--name", "name"), ("--image", "source"), ("--shim", "shim")):
        a[key] = given.get(option, a[key])
    if flags["--use-here"]:
        a["here"] = True
    if scripted and a["rc"] is None:
        a["rc"] = False                                            # a scripted call never writes the rc block
    words = fold(a, words) + passed
    mac = s["_host"]["os"] == "mac"
    header(s)
    if asking and "--mode" not in given:
        mode(a, asker, mac)
    if mac and a["mode"] != "native":
        return refuse(MAC_IMAGE)
    if a["mode"] == "from-image":
        return taken(a, asker, asking, sure, scripted, answers, packages)
    if asking and a["mode"] == "image":
        _, s, packages = bs.options([f"machine={a['himinbjorg']}", *words])
        what(a, asker, s, packages, words, flags["--try"], step="1/4")
        how(a, asker, step="2/4")
        image_step(a, asker, "3/4")
    elif asking:
        where(a, asker)
        _, s, packages = bs.options([f"machine={a['himinbjorg']}", *words])
        what(a, asker, s, packages, words, flags["--try"])
        how(a, asker)
    else:
        print()
        print(f"  {OK('saved answers')} in {answers or root / 'machine.toml'} [install]: nothing asked "
              f"{DIM('(--ask asks again)')}")
    if a["mode"] == "image" and not asking:
        a["image"] = image_file(a, given.get("--to", "")) if (scripted or "--to" in given or not a["image"]) else a["image"]
    elif a["mode"] == "image" and "--to" in given:
        a["image"] = image_file(a, given["--to"])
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
    keeps = a["mode"] != "image" or a["here"] or Path(a["himinbjorg"]).is_dir()   # the file alone makes no Himinbjorg
    if flags["--dry-run"] or sure and scripted:                  # a look, or the line's own set: the answers stay
        print(DIM("  (the saved answers are left as they are)"))
    elif keeps:
        file = save(a, packages)
        print(f"  {OK('saved')} in {file}" + (DIM("  (a rerun asks nothing; --ask asks again)") if choice == "s" else ""))
    else:
        print(DIM(f"  (no Himinbjorg at {a['himinbjorg']}, and the image alone makes none: nothing saved)"))
    if a["mode"] == "image" and choice == "d":
        definition, line = images.plan(image_answers(a, packages), " ".join(
            ([f"@{a['toolkit']}"] if a["toolkit"] else []) + list(a["tools"])), words, Path(a["image"]),
            Path(a["downloads"]) if a["downloads"] else Path(a["himinbjorg"]) / "forge" / "downloads", a["dirty"])
        print(definition.rstrip())
        print(" ".join(line))
        print(DIM("  (a dry run: nothing built)"))
        return 0
    if a["mode"] == "image" and choice == "b":
        sys.stdout.flush()
        return build_image(a, packages, words, asker, terminal)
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
