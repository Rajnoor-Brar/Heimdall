#!/usr/bin/env python3
"""A mock of plan 28's installer: how ./install.sh will ask, choose and summarise. It builds nothing and writes
nothing: its recipes are a sample written here (the plan's design, the lab PC's releases), not recipes/.

    python3 .plans/design_plans/28_recipes/mock_install.py              # the questions, as on a first install
    python3 .plans/design_plans/28_recipes/mock_install.py --as mac     # as an Apple Silicon Mac would see it
    python3 .plans/design_plans/28_recipes/mock_install.py --saved      # a rerun: saved answers, nothing asked
    python3 .plans/design_plans/28_recipes/mock_install.py --saved --ask  # a rerun that asks again
    python3 .plans/design_plans/28_recipes/mock_install.py --saved --fast # b at the end: the progress, 4x faster
    (the first question, "how": n native, i build an image, f from an image)
"""

from __future__ import annotations

import difflib
import os
import platform
import re
import shutil
import sys
import time

# ── the sample recipes: what recipes/packages/<name>.toml would hold ──────────────────────────────
# releases: [(release, status)], the default first; ready: a conda-forge package exists;
# when: (condition, what it adds) — conditions as the plan's [[when]] blocks
P = {
    "python":       dict(kind="none", group="core", rel=[("3.12", "proven")], needs=[], ready=True, gb=0.4, min=2),
    "lhapdf":       dict(group="core", rel=[("6.5.6", "proven")], needs=["python"], ready=True, gb=0.3, min=4,
                         when=[("os=mac", "patch mac-python.patch")]),
    "pdfsets":      dict(kind="none", group="core", rel=[("—", "proven")], needs=["lhapdf"], ready=False, gb=1.2, min=3),
    "hepmc3":       dict(group="core", rel=[("3.3.1", "proven")], needs=["python"], ready=True, gb=0.2, min=5,
                         when=[("os=mac", "patch iterator.patch")]),
    "fastjet":      dict(group="core", rel=[("3.5.0", "proven"), ("3.5.3", "new")], needs=[], ready=True, gb=0.1, min=4,
                         when=[("always", "patch siscone-thread-local-ranlux.patch"),
                               ("os=mac", "patch iterator.patch")]),
    "fjcontrib":    dict(group="core", rel=[("1.104", "proven")], needs=["fastjet"], ready=True, gb=0.1, min=3),
    "root":         dict(group="core", rel=[("6.40.04", "proven"), ("6.42.00", "new")], needs=["python"], ready=True,
                         gb=3.5, min=75,
                         when=[("os=mac", "patch mac-llvm-headers.patch; -Dcocoa=ON -Druntime_cxxmodules=OFF"),
                               ("os=mac release>=6.42", "patch mac-llvm-programstack.patch"),
                               ("release>=6.42", "-Dbuiltin_civetweb=ON -Dbuiltin_vdt=ON")]),
    "yoda":         dict(group="core", rel=[("2.1.4", "proven"), ("2.1.5", "new")], needs=["python"], ready=True,
                         gb=0.2, min=6, when=[("os=mac", "patch mac-python.patch")]),
    "rivet":        dict(group="core", rel=[("4.1.4", "proven"), ("4.1.5", "new")], needs=["yoda", "hepmc3", "fjcontrib"],
                         ready=True, gb=0.6, min=20, when=[("os=mac", "patch mac-python.patch")]),
    "pythia8":      dict(group="core", rel=[("8318", "proven")], needs=["lhapdf", "hepmc3", "fastjet", "pdfsets"],
                         ready=True, gb=0.3, min=8,
                         when=[("has=root", "--with-root"), ("has=rivet", "--with-rivet")]),
    "thepeg":       dict(group="core", rel=[("2.3.0", "proven")], needs=["lhapdf", "hepmc3", "rivet", "fastjet"],
                         ready=False, gb=0.3, min=10, when=[("os=mac", "-D_LIBCPP_ENABLE_CXX17_REMOVED_* -lc++")]),
    "herwig":       dict(group="core", rel=[("7.3.0", "proven")], needs=["thepeg"], ready=False, gb=0.8, min=35,
                         when=[("os=mac", "-D_LIBCPP_ENABLE_CXX17_REMOVED_* -lc++")]),
    "delphes":      dict(group="core", rel=[("3.5.1", "proven")], needs=["root", "pythia8"], ready=False, gb=0.2, min=6),
    "sherpa":       dict(group="extra", rel=[("3.0.5", "proven")], needs=["lhapdf", "hepmc3", "rivet"], ready=False,
                         gb=0.9, min=40),
    "madgraph":     dict(group="extra", rel=[("3.8.1", "proven")], needs=["python", "lhapdf", "qcdloop"], ready=False,
                         gb=1.5, min=25, when=[("os=mac", "HEPToolsInstallers patch (sed -i, <exception>)")]),
    "qcdloop":      dict(group="extra", rel=[("1.9.0", "proven")], needs=[], ready=False, gb=0.05, min=1,
                         when=[("os=mac arch=arm64", "patch arm64-config.patch")]),
    "whizard":      dict(group="extra", rel=[("3.1.8", "proven")], needs=["hepmc3", "fastjet", "lhapdf", "pythia8", "pdfsets"],
                         ready=False, gb=0.8, min=45),
    "madanalysis5": dict(group="extra", rel=[("1.11.1", "proven"), ("1.11.3", "new")], needs=["root", "delphes", "fastjet"],
                         ready=False, gb=0.4, min=5, when=[("os=mac", "patch algorithm.patch")]),
    "onnxruntime":  dict(group="extra", rel=[("1.29.0", "proven"), ("1.32.0", "new")], needs=[], ready=True, gb=0.2, min=1,
                         when=[("os=mac", "url: the osx-{machine} release")]),
    "geant4":       dict(group="extra", rel=[("11.4.2", "proven")], needs=[], ready=True, gb=2.5, min=40),
    "hdf5":         dict(group="extra", rel=[("2.2.0", "proven")], needs=[], ready=True, gb=0.3, min=8),
}
KITS = {   # the toolkits' real descriptions (recipes/toolkits/), their sets simplified
    "standard":   ("the core: generators, Rivet, ROOT, LHAPDF, Delphes", [n for n, p in P.items() if p["group"] == "core"]),
    "lab":        ("the lab PC's stack: the core, the extra generators, Delphes, HDF5, ONNX Runtime, Geant4",
                   [n for n, p in P.items() if p["group"] == "core"] + ["sherpa", "madgraph", "whizard", "hdf5", "onnxruntime", "geant4"]),
    "primary":    ("the primary workflow: the lab PC's stack, MadAnalysis 5 and HepMC2",
                   [n for n, p in P.items() if p["group"] == "core"] + ["sherpa", "madgraph", "whizard", "hdf5", "onnxruntime",
                                                                         "geant4", "madanalysis5"]),
    "generators": ("event generators side by side: Pythia 8, Herwig 7, Sherpa, Whizard, MadGraph5_aMC@NLO",
                   ["pythia8", "herwig", "sherpa", "whizard", "madgraph"]),
    "bsm-recast": ("BSM reinterpretation: MadGraph, Delphes, MadAnalysis 5, Contur on Rivet", ["madgraph", "delphes", "madanalysis5", "rivet"]),
    "tuning":     ("generator tuning: Professor, on Rivet and YODA", ["rivet", "yoda"]),
}

# ── the terminal ──────────────────────────────────────────────────────────────────────────────────
TTY = sys.stdout.isatty()
def c(code: str, text: str) -> str: return f"\033[{code}m{text}\033[0m" if TTY else text
B, DIM, OK, WARN, BAD, ACC = (lambda t: c("1", t)), (lambda t: c("2", t)), (lambda t: c("32", t)), \
    (lambda t: c("33", t)), (lambda t: c("31", t)), (lambda t: c("36", t))
ANSI = re.compile(r"\033\[[0-9;]*m")
def pad(text: str, width: int) -> str:
    return text + " " * max(0, width - len(ANSI.sub("", text)))

W = min(shutil.get_terminal_size((100, 30)).columns, 110)

def rule(title: str, step: str = "") -> None:
    print()
    head = f"── {step + '  ' if step else ''}{title} "
    print(B(head + "─" * max(0, W - len(head))))

def ask(prompt: str, default: str = "") -> str:
    shown = f" [{ACC(default)}]" if default else ""
    try:
        answer = input(f"  {prompt}{shown}: ").strip()
    except EOFError:
        print()
        answer = ""
    return answer or default

def status_mark(status: str) -> str:
    return {"proven": OK("proven"), "new": WARN("new"), "broken": BAD("broken")}[status]

def version_key(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v))

# ── the host ──────────────────────────────────────────────────────────────────────────────────────
def host(as_: str) -> dict:
    if as_ == "mac":
        return dict(os="mac", arch="arm64", label="macOS 27 arm64 (as --as mac)", compiler="clang 23 (the base's)", cpus=10, gb=16)
    if as_ == "linux":
        return dict(os="linux", arch="x86_64", label="Linux x86_64 (as --as linux)", compiler="gcc 13 (the base's)", cpus=20, gb=64)
    system = "mac" if sys.platform == "darwin" else "linux"
    arch = {"aarch64": "arm64", "AMD64": "x86_64"}.get(platform.machine(), platform.machine())
    gb = 0
    try:
        gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // 2**30
    except (ValueError, OSError, AttributeError):
        pass
    return dict(os=system, arch=arch, label=f"{platform.system()} {platform.release()} {arch}",
                compiler="gcc 13 (the base's)" if system == "linux" else "clang 23 (the base's)",
                cpus=os.cpu_count() or 1, gb=gb or 16)

def applies(cond: str, h: dict, name: str, release: str, chosen: set[str]) -> bool:
    if cond == "always":
        return True
    for part in cond.split():
        key, _, value = part.partition("=") if "=" in part and ">=" not in part else part.partition(">=")
        if key == "os" and h["os"] != value: return False
        if key == "arch" and h["arch"] != value: return False
        if key == "has" and value not in chosen: return False
        if key == "release" and version_key(release) < version_key(value): return False
    return True

# ── choosing ──────────────────────────────────────────────────────────────────────────────────────
def closure(names: list[str]) -> tuple[list[str], list[str]]:
    """In build order (P's), with what each needs; the second list: what was added for them."""
    want, seen = list(names), set()
    def add(n):
        if n in seen: return
        seen.add(n)
        for m in P[n]["needs"]: add(m)
    for n in want: add(n)
    order = [n for n in P if n in seen]
    return order, [n for n in order if n not in want]

def tool_table() -> list[str]:
    rows = []
    print(f"  {pad(DIM('#'), 3)}  {pad(B('tool'), 15)} {pad(B('default'), 17)} {pad(B('also'), 28)} {pad(B('group'), 6)} {B('ready-made')}")
    for i, (n, p) in enumerate(P.items(), 1):
        default, status = p["rel"][0]
        also = ", ".join(f"{r} ({s})" for r, s in p["rel"][1:]) or "—"
        print(f"  {i:>3}  {n:<15} {default:<8} {pad(status_mark(status), 8)} {also:<28} {p['group']:<6} {'yes' if p['ready'] else '—'}")
        rows.append(n)
    return rows

def parse_picks(text: str, rows: list[str]) -> tuple[list[str], list[str]]:
    picked, unknown = [], []
    for word in re.split(r"[,\s]+", text.strip()):
        if not word: continue
        if re.fullmatch(r"\d+-\d+", word):
            a, b = map(int, word.split("-"))
            picked += [rows[i - 1] for i in range(a, b + 1) if 1 <= i <= len(rows)]
        elif word.isdigit():
            if 1 <= int(word) <= len(rows):
                picked.append(rows[int(word) - 1])
            else:
                unknown.append(f"#{word}")
        elif word in P:
            picked.append(word)
        else:
            unknown.append(word)
    return list(dict.fromkeys(picked)), unknown

def pick_release(name: str, asked: str) -> tuple[str | None, str]:
    listed = [r for r, _ in P[name]["rel"]]
    if asked in listed:
        return asked, ""
    prefixed = [r for r in listed if r.startswith(asked)]
    if prefixed:
        best = max(prefixed, key=version_key)
        return best, f"{name}={asked}: the newest listed release it matches, {best}"
    below = [r for r in listed if version_key(r) <= version_key(asked)]
    nearest = max(below, key=version_key) if below else min(listed, key=version_key)   # the newest not past it
    return None, (f"{name} {asked} is not a listed release (listed: {', '.join(listed)}); the nearest is {nearest}. "
                  f"{name}={nearest} takes it, or --try {name}={asked} builds {asked} on {nearest}'s recipe, marked new")

# ── progress (a mock: the timings are made up, the drawing is the design) ─────────────────────────────────────
#: each package's tarball (MB) and how many objects it compiles, roughly
TAR = dict(lhapdf=13, hepmc3=1.2, fastjet=1.7, fjcontrib=3, root=190, yoda=4, rivet=26, pythia8=31, thepeg=12,
           herwig=48, delphes=7, sherpa=60, madgraph=270, qcdloop=1, whizard=58, madanalysis5=30, onnxruntime=9,
           geant4=40, hdf5=20)
OBJ = dict(lhapdf=90, hepmc3=60, fastjet=150, fjcontrib=110, root=4200, yoda=120, rivet=900, pythia8=260, thepeg=640,
           herwig=1300, delphes=210, sherpa=1700, madgraph=180, qcdloop=40, whizard=900, madanalysis5=220,
           onnxruntime=0, geant4=2600, hdf5=480)
SPEED = 1.0                                                       # --fast: 4x

def bar(done: float, width: int = 24) -> str:
    done = max(0.0, min(1.0, done))
    full = int(done * width)
    part = ("", "▏", "▎", "▍", "▌", "▋", "▊", "▉")[int((done * width - full) * 8)] if full < width else ""
    return ACC("█" * full + part) + DIM("░" * (width - full - len(part)))

def clock(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 3600}:{seconds // 60 % 60:02d}:{seconds % 60:02d}" if seconds >= 3600 else f"{seconds // 60}:{seconds % 60:02d}"

def size(mb: float) -> str:
    return f"{mb / 1024:.1f} GB" if mb >= 1024 else f"{mb:.1f} MB" if mb < 10 else f"{mb:.0f} MB"

class Board:
    """Lines redrawn in place on a terminal; on a pipe or a log, only the lines marked final, once each."""
    def __init__(self):
        self.drawn = 0
    def draw(self, lines: list[str]) -> None:
        if not TTY:
            return
        if self.drawn:
            sys.stdout.write(f"\033[{self.drawn}F")
        for line in lines:
            sys.stdout.write("\033[2K" + line + "\n")
        self.drawn = len(lines)
        sys.stdout.flush()
    def settle(self, line: str) -> None:
        """A finished line, above the live ones: kept on a terminal, the only output on a pipe."""
        if TTY and self.drawn:
            sys.stdout.write(f"\033[{self.drawn}F\033[J")
            self.drawn = 0
        print(line)

def fetch_and_build(a: dict, h: dict, order: list[str]) -> None:
    import random
    rnd = random.Random(28)
    built = [n for n in order if not (a["ready"] and P[n]["ready"])]
    ready = [n for n in order if n not in built]
    files = [(n, a["releases"].get(n, P[n]["rel"][0][0])) for n in built if n in TAR]
    total_mb = sum(TAR[n] for n, _ in files)
    board = Board()

    # the base: pixi's own lines, under one bar
    rule("the base")
    t0 = time.time()
    steps = 40 + 8 * len(ready)
    for i in range(steps + 1):
        board.draw([f"  {pad('base', 14)} {bar(i / steps)} {i * 100 // steps:>3}%  "
                    f"{DIM(f'solving, then {227 + 8 * len(ready)} conda-forge packages')}  {clock(time.time() - t0)}"])
        time.sleep(0.02 / SPEED)
    board.settle(f"  {OK('✓')} {pad('base', 12)} {227 + 8 * len(ready)} packages{(', ready-made: ' + ', '.join(ready)) if ready else ''}"
                 f"  {DIM(clock(time.time() - t0))}")

    if not files:
        print(); print(f"  {OK('done')}: everything ready-made, in {a['himinbjorg']}  {DIM('(mock)')}"); return
    # the downloads: four at a time, each with its bytes, rate and time left; the total under them
    rule("downloads")
    print(DIM(f"  {len(files)} archives, {size(total_mb)}, four at a time into {a['downloads'] or a['himinbjorg'] + '/downloads'}"))
    queue = list(files)
    live: dict[str, dict] = {}
    got_mb, t0 = 0.0, time.time()
    while queue or live:
        while queue and len(live) < 4:
            n, r = queue.pop(0)
            live[n] = dict(r=r, mb=TAR[n], got=0.0, rate=rnd.uniform(4, 14), t=time.time())
        tick = 0.05 / SPEED
        for n in list(live):
            f = live[n]
            step = min(f["mb"] - f["got"], f["rate"] * rnd.uniform(0.6, 1.3) * tick * SPEED * 8)
            f["got"] += step
            got_mb += step
            if f["got"] >= f["mb"] - 1e-9:
                took = f["mb"] / f["rate"]                          # as a real line says it: the file's own time
                board.settle(f"  {OK('✓')} {pad(n + '-' + f['r'], 26)} {size(f['mb']):>8}  {DIM('sha256 ok')}  {DIM(clock(took))}")
                del live[n]
        lines = []
        for n, f in live.items():
            rate = f["rate"]
            left = (f["mb"] - f["got"]) / rate
            lines.append(f"    {pad(n + '-' + f['r'], 26)} {bar(f['got'] / f['mb'], 20)} {f['got'] / f['mb'] * 100:>3.0f}%  "
                         f"{size(f['got']):>7} / {size(f['mb']):<7} {rate:>5.1f} MB/s  {DIM('ETA ' + clock(left))}")
        elapsed = time.time() - t0
        eta = (total_mb - got_mb) / max(sum(f["rate"] for f in live.values()), 1)
        lines.append(f"  {B(pad('all', 28))} {bar(got_mb / total_mb if total_mb else 1, 20)} {got_mb / total_mb * 100 if total_mb else 100:>3.0f}%  "
                     f"{size(got_mb):>7} / {size(total_mb):<7} {'':>11}  {DIM('ETA ' + clock(eta))}")
        board.draw(lines)
        time.sleep(tick)
    board.settle(f"  {OK('all downloaded')}  {size(total_mb)} in {clock(time.time() - t0)}")

    # the builds: one at a time, each through its stages; compiling with its objects; the whole under it
    rule("building")
    weights = {n: P[n]["min"] for n in built}                    # minutes, the recipes' estimate
    total_w, done_w, t0 = sum(weights.values()), 0.0, time.time()
    for i, n in enumerate(built, 1):
        r = a["releases"].get(n, P[n]["rel"][0][0])
        patches = [w.split()[1] for c_, w in P[n].get("when", []) if w.startswith("patch") and applies(c_, h, n, r, set(order))]
        stages = [("unpack", 6)] + [(f"patch {p}", 2) for p in patches]
        if P[n].get("kind") != "none":
            stages += [("configure", 12), ("compile", max(1, OBJ.get(n, 0)) and 40), ("install", 8)]
        stages += [("check", 6)]
        t1 = time.time()
        objs = OBJ.get(n, 0)
        for stage, ticks in stages:
            for k in range(ticks + 1):
                frac = k / ticks
                if stage == "compile" and objs:
                    detail = f"{bar(frac, 20)} {int(frac * objs):>5}/{objs} objects"
                else:
                    detail = DIM("…" if frac < 1 else "")
                share = (sum(tk for _, tk in stages[:stages.index((stage, ticks))]) + k) / sum(tk for _, tk in stages)
                overall = (done_w + weights[n] * share) / total_w
                elapsed = time.time() - t0
                board.draw([f"    {pad(f'{n} {r}', 22)} {pad(stage, 30)} {detail}",
                            f"  {B(pad(f'[{i}/{len(built)}]', 24))} {bar(overall, 20)} {overall * 100:>3.0f}%  "
                            f"{DIM('elapsed ' + clock((done_w + weights[n] * share) * 60))}  {DIM('left ~' + clock((total_w - done_w - weights[n] * share) * 60))}"
                            f"  {DIM('log: forge/logs/' + n + '.log')}"])
                time.sleep(0.012 / SPEED)
        done_w += weights[n]
        extra = f"  {DIM('patched: ' + ', '.join(patches))}" if patches else ""
        board.settle(f"  {OK('✓')} {pad(f'{n} {r}', 22)} {DIM(clock(weights[n] * 60 * rnd.uniform(0.85, 1.15)))}  checks ok{extra}")
    print()
    print(f"  {OK('done')}: {len(built)} built, {len(ready)} ready-made, in {a['himinbjorg']}  {DIM('(mock: nothing was built)')}")
    print(f"  load it with: source gjallarhorn.sh")

# ── the image modes (a mock: no runtime is called) ───────────────────────────────────────────────────────────────
def preflight(rows: list[tuple[str, bool, str]]) -> bool:
    for what, ok, said in rows:
        print(f"  {OK('✓') if ok else BAD('✗')} {pad(what, 14)} {DIM(said)}")
    return all(ok for _, ok, _ in rows)

def image_build(a: dict, h: dict, order: list[str]) -> int:
    name = ask("the image's name", a["kit"] or "heimdall")
    print("  j  just the file       nothing installed or changed here")
    print("  u  use it here too     then installed as 'from an image' (the shim)")
    use = ask("j or u", "j").lower()[:1] == "u"
    default = f"{a['himinbjorg']}/images/{name}.sif"
    out = os.path.expanduser(ask("write it to", default))
    runtime = shutil.which("apptainer") or shutil.which("singularity")
    rule("preflight")
    free = shutil.disk_usage(os.path.dirname(out) if os.path.isdir(os.path.dirname(out)) else os.path.expanduser("~")).free / 2**30
    ok = preflight([("runtime", bool(runtime), runtime or "no apptainer or singularity on PATH"),
                    ("--fakeroot", True, "a test build passed (mock)"),
                    ("free space", free > 25, f"{free:.0f} GB under {os.path.dirname(out)}; 25 GB while building"),
                    ("checkout", True, "clean (mock)"),
                    ("architecture", True, f"{h['arch']}: the image runs on {h['arch']} Linux only")])
    if not ok:
        print(f"  {WARN('the preflight failed')}: fix what it names, or choose native"); return 1
    print()
    print("  where  h here          s a Slurm job (this machine's [slurm])")
    where = ask("h or s", "h").lower()[:1]
    print()
    print(DIM(f"  {runtime or 'apptainer'} build --fakeroot --bind {a['himinbjorg']}/forge/downloads:/mnt {out} <stage>/heimdall.def"))
    print(DIM("  inside: python3 /opt/heimdall/recipes/install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg"))
    print(DIM(f"  labels: heimdall.revision, .packages = {'@' + a['kit'] if a['kit'] else ' '.join(a['tools'])}, .built, .arch = {h['arch']}, .answers"))
    if where == "s":
        print(f"  {OK('submitted')} {DIM('(mock) as one Slurm job: its progress in heimdall runs and its log')}"); return 0
    if ask("build now? y/n", "y").lower().startswith("y"):
        fetch_and_build(a, h, order)
        print(f"  {OK('made')} {out}  {DIM('(mock)')}")
        if use:
            print(f"  then installed here as from an image: {DIM('apptainer run ' + out + ' --install-shim ~/bin --shell')}")
    return 0

def from_image(a: dict, h: dict) -> int:
    rule("the image", "1/2")
    print(DIM("  a .sif on this machine, or host:path (a Host of ~/.ssh/config: lab:Himinbjorg/images/primary.sif)"))
    source = ask("image", "lab:Himinbjorg/images/primary.sif")
    if source.startswith(("http://", "https://", "docker://", "oras://", "library://")):
        print(f"    {BAD('not from a registry')}: images stay private (doc:images); a path or host:path"); return 1
    remote = ":" in source and not os.path.exists(source)
    parent = os.path.abspath(os.path.expanduser(ask("put Himinbjorg in", "~")))
    a["himinbjorg"] = os.path.join(parent, "Himinbjorg")
    name = os.path.basename(source.split(":")[-1])
    target = f"{a['himinbjorg']}/images/{name}"
    shim = ask("the shim's folder", "~/bin")
    rule("checks and copy", "2/2")
    preflight([("runtime", bool(shutil.which("apptainer") or shutil.which("singularity")), "apptainer"),
               ("labels", True, "revision 37efd2fa, packages @primary, built 2026-12-12 (mock)"),
               ("architecture", True, f"image x86_64, this machine {h['arch']}")])
    if remote:
        board, mb, got, t0 = Board(), 9800.0, 0.0, time.time()
        while got < mb:
            got = min(mb, got + 180 * SPEED)
            board.draw([f"    {pad(name, 26)} {bar(got / mb, 20)} {got / mb * 100:>3.0f}%  {size(got):>7} / {size(mb):<7}  "
                        f"{DIM('rsync from ' + source.split(':')[0])}"])
            time.sleep(0.03)
        board.settle(f"  {OK('✓')} {pad(name, 26)} {size(mb):>8}  {DIM('copied to ' + target)}")
    print(f"  {OK('✓')} shim         {DIM(os.path.expanduser(shim) + '/heimdall, gjallarhorn in ~/.bashrc and ~/.zshrc')}")
    print()
    print(DIM(f"  would write {a['himinbjorg']}/machine.toml:  [install] mode = \"from-image\", image = \"{name}\", source = \"{source}\""))
    print(f"  {OK('done')} {DIM('(mock)')}: heimdall now runs in the image; gjallarhorn <title> opens a shell in it")
    return 0

# ── the flow ──────────────────────────────────────────────────────────────────────────────────────
def main(argv: list[str]) -> int:
    global SPEED
    as_ = argv[argv.index("--as") + 1] if "--as" in argv else ""
    SPEED = 4.0 if "--fast" in argv else 1.0
    h = host(as_)
    saved = "--saved" in argv and "--ask" not in argv
    home = os.path.expanduser("~")

    print(B("Heimdall's installer") + DIM("   (a mock of design plan 28: nothing is built or written)"))
    print(f"  host       {h['label']}, {h['cpus']} CPUs, {h['gb']} GB")
    print(f"  base       conda-forge, through pixi 0.85.0 · compiler {h['compiler']}")
    print(f"  Python     {sys.version.split()[0]} (runs the installer only; the stack gets its own)")

    a = dict(himinbjorg=f"{home}/Himinbjorg", downloads="", kit="primary", tools=[], ready=False,
             releases={}, cores="0", root_cores="0", graphics="ON" if h["os"] == "linux" else "OFF")
    if h["os"] == "mac":
        a["releases"] = {"root": "6.42.00", "fastjet": "3.5.3", "yoda": "2.1.5", "rivet": "4.1.5", "madanalysis5": "1.11.3"}
    if saved:
        print()
        print(f"  {OK('saved answers')} in {a['himinbjorg']}/machine.toml [install]: nothing asked {DIM('(--ask asks again)')}")
        return summary_and_act(a, h, closure(KITS[a["kit"]][1]))

    # 0 — how
    rule("how", "0/4")
    print("  n  native here         build the stack on this machine, into Himinbjorg (the default)")
    print("  i  build an image      the stack compiled into one Apptainer image: just the file, or used here too")
    print("  f  from an image       a ready image (a path, or host:path over ssh): no compile, a shim installed")
    while True:
        mode = ask("n, i or f", "n").lower()[:1]
        if mode in ("i", "f") and h["os"] == "mac":
            print(f"    {BAD('an image runs on Linux of its own architecture')}: on a Mac, native"); continue
        if mode in ("n", "i", "f"):
            break
    a["mode"] = {"n": "native", "i": "image", "f": "from-image"}[mode]
    if a["mode"] == "from-image":
        return from_image(a, h)

    # 1 — where
    rule("where it goes", "1/4")
    print(DIM("  Himinbjorg holds the base, the stack, the apps and the runs; several checkouts may share it."))
    print(DIM("  It is always a folder named Himinbjorg: say where to put it."))
    parent = ask("put Himinbjorg in", "~")
    parent = os.path.abspath(os.path.expanduser(parent))
    if os.path.basename(parent) == "Himinbjorg":                    # they named Himinbjorg itself: its parent
        parent = os.path.dirname(parent)
        print(DIM(f"    (that is Himinbjorg itself: put in {parent})"))
    while not os.path.isdir(parent) or not os.access(parent, os.W_OK):
        why = "no such folder" if not os.path.isdir(parent) else "not writable"
        print(f"    {BAD(parent + ': ' + why)}")
        parent = os.path.abspath(os.path.expanduser(ask("put Himinbjorg in", "~")))
    a["himinbjorg"] = os.path.join(parent, "Himinbjorg")
    free = shutil.disk_usage(parent).free / 2**30
    print(f"    → {B(a['himinbjorg'])}   {free:.0f} GB free there")
    there = os.path.isdir(a["himinbjorg"])
    print(f"    {WARN('exists')}: what is built there is kept; a package builds only if its recipe changed" if there
          else "    new: made when the build starts")
    a["downloads"] = os.path.expanduser(ask("downloads (about 6 GB, kept across rebuilds)", f"{a['himinbjorg']}/downloads"))

    # 2 — what
    rule("what to build", "2/4")
    print("  a  a toolkit           a named set, with its own changes to the recipes")
    print("  t  tools               ticked from the list; what each needs comes with it")
    print("  b  both                a toolkit, then tools added to it")
    mode = ask("a, t or b", "a").lower()[:1]
    chosen: list[str] = []
    if mode in ("a", "b"):
        print()
        kits = list(KITS)
        for i, k in enumerate(kits, 1):
            print(f"  {i:>3}  {ACC('@' + k):<24} {KITS[k][0]}")
        while True:
            word = ask("toolkit (number or name)", str(kits.index(a["kit"]) + 1)).lstrip("@")
            k = kits[int(word) - 1] if word.isdigit() and 1 <= int(word) <= len(kits) else word
            if k in KITS:
                a["kit"] = k
                chosen = list(KITS[k][1])
                break
            near = difflib.get_close_matches(k, kits, n=3)
            print(f"    {BAD('no toolkit ' + repr(k))}" + (f"; did you mean {', '.join('@' + n for n in near)}?" if near else ""))
    else:
        a["kit"] = ""
    if mode in ("t", "b"):
        print()
        rows = tool_table()
        print(DIM("  numbers, ranges or names: 7 9-11 sherpa"))
        while True:
            picked, unknown = parse_picks(ask("tools", ""), rows)
            for u in unknown:
                if u.startswith("#"):
                    print(f"    {BAD('no tool ' + u)} (1 to {len(rows)})"); continue
                near = difflib.get_close_matches(u, list(P), n=3, cutoff=0.5)
                print(f"    {BAD('no recipe ' + repr(u))}" + (f"; did you mean {', '.join(near)}?" if near else "")
                      + DIM("  (your own: Himinbjorg's recipes/<name>.toml)"))
            if picked and not unknown:
                break
            if not picked and not unknown and chosen:
                break
            if not picked and not unknown:
                print(DIM("    pick at least one"))
        a["tools"] = [t for t in picked if t not in chosen]
        chosen += a["tools"]

    order, added = closure(chosen)
    if added:
        print(f"    {DIM('needed by those, added:')} {', '.join(added)}")

    ready = [n for n in order if P[n]["ready"]]
    print()
    print(f"  {len(ready)} of {len(order)} exist ready-made on conda-forge: minutes instead of hours, but not patched by Heimdall")
    print(DIM("  (FastJet's SISCone patch, for one; and what they need must be ready-made too)"))
    a["ready"] = ask("take them ready-made? y/n", "n").lower().startswith("y")

    # releases
    several = [n for n in order if len(P[n]["rel"]) > 1]
    if several:
        print()
        print("  These have more than one release; the default is the proven one:")
        for n in several:
            now = a["releases"].get(n, P[n]["rel"][0][0])
            print(f"    {n:<14} " + "  ".join((B(r) if r == now else r) + f" {status_mark(s)}" for r, s in P[n]["rel"]))
        print(DIM("  name=version to change one (root=6.42); a prefix takes the newest it matches"))
        while True:
            text = ask("releases (Enter keeps these)", "")
            bad = False
            for word in text.split():
                name, _, v = word.partition("=")
                if name not in P:
                    print(f"    {BAD('no recipe ' + repr(name))}"); bad = True; continue
                got, note = pick_release(name, v)
                if got is None:
                    print(f"    {BAD(note)}"); bad = True; continue
                a["releases"][name] = got
                if note: print(f"    {note}")
                if dict(P[name]["rel"])[got] != "proven":
                    print(f"    {WARN(f'{name} {got} is new: no build has proven it yet')}")
            if not bad:
                break

    # 3 — how
    rule("how hard to work the machine", "3/4")
    idle = max(1, h["cpus"] - int(os.getloadavg()[0])) if hasattr(os, "getloadavg") else h["cpus"]
    print(f"  cores: compilers at once; 0 takes the CPUs idle when it starts ({idle} now)")
    a["cores"] = ask("cores", a["cores"])
    print(f"  root_cores: ROOT's and Rivet's, about 1.3 GB each; 0 gives {max(1, int(h['gb'] / 1.3))} here")
    a["root_cores"] = ask("root_cores", a["root_cores"])
    a["graphics"] = ask("graphics (ROOT's and Geant4's viewers) ON/OFF", a["graphics"]).upper()

    return summary_and_act(a, h, (order, added))

def summary_and_act(a: dict, h: dict, plan: tuple[list[str], list[str]]) -> int:
    order, added = plan
    rule("what will happen", "4/4")
    print(f"  into {a['himinbjorg']}   downloads {a['downloads'] or a['himinbjorg'] + '/downloads'}")
    what = (f"@{a['kit']}" if a["kit"] else "") + (" + " if a["kit"] and a["tools"] else "") + " ".join(a["tools"])
    print(f"  set  {what}   cores {a['cores']}, root_cores {a['root_cores']}, graphics {a['graphics']}")
    print()
    print(f"  {pad(B('package'), 14)} {pad(B('release'), 10)} {'':<8}  {pad(B('from'), 11)} {B('this host adds')}")
    gb = mins = 0.0
    chosen = set(order)
    for n in order:
        p = P[n]
        release = a["releases"].get(n, p["rel"][0][0])
        status = dict(p["rel"])[release]
        source = "conda-forge" if a["ready"] and p["ready"] else "source"
        adds = [what for cond, what in p.get("when", []) if applies(cond, h, n, release, chosen)]
        if source == "conda-forge":
            adds = []
        mark = DIM(" (needed)") if n in added else ""
        print(f"  {n:<14} {release:<10} {pad(status_mark(status), 8)}  {source:<11} {DIM('; '.join(adds)) or DIM('—')}{mark}")
        gb += p["gb"] if source == "source" else p["gb"] * 0.6
        mins += p["min"] if source == "source" else 0.5
    print()
    print(f"  about {gb:.0f} GB and {mins / 60:.1f} h at full cores {DIM('(the base: 2 GB, 5 min more on a first install)')}")
    parent = os.path.dirname(a["himinbjorg"])
    if os.path.isdir(parent):
        free = shutil.disk_usage(parent).free / 2**30
        if free < gb + 2 + 6:
            print(f"  {WARN(f'only {free:.0f} GB free in {parent}')}: the build, the base and the downloads want about {gb + 8:.0f}")
    new = [n for n in order if dict(P[n]["rel"])[a["releases"].get(n, P[n]["rel"][0][0])] == "new"]
    if new:
        print(f"  {WARN('new releases')} {', '.join(new)}: never proven by a build; a failure stops there and names its log")

    print()
    if a.get("mode") == "image":
        return image_build(a, h, order)
    print("  b  build      d  dry run (the whole build as a bash script)      s  save the answers only      q  quit")
    choice = ask("b, d, s or q", "d").lower()[:1]
    if choice in ("b", "d", "s"):
        print()
        print(DIM(f"  would write {a['himinbjorg']}/machine.toml (its comments kept):"))
        print(DIM("  [install]"))
        print(DIM(f"  toolkit  = \"{a['kit']}\""))
        print(DIM(f"  tools    = {a['tools']}".replace("'", '"')))
        print(DIM(f"  from     = \"{'conda-forge' if a['ready'] else 'source'}\""))
        print(DIM(f"  [settings]  cores = {a['cores']}, root_cores = {a['root_cores']}, graphics = \"{a['graphics']}\""))
        for n, r in a["releases"].items():
            if r != P[n]["rel"][0][0]:
                print(DIM(f"  [packages.{n}]  release = \"{r}\""))
    if choice == "d":
        print()
        shown = [n for n in order if P[n].get("kind") != "none"][:3]
        for n in shown:
            release = a["releases"].get(n, P[n]["rel"][0][0])
            print(DIM(f"  # ── {n} {release}"))
            print(DIM(f"  tar xf downloads/{n}-{release}.tar.gz -C forge/src/{n} --strip-components=1"))
            for cond, what in P[n].get("when", []):
                if applies(cond, h, n, release, set(order)) and what.startswith("patch"):
                    print(DIM(f"  patch -d forge/src/{n} -p0 -i recipes/packages/{n}/{what.split()[1]}"))
        print(DIM(f"  # … {len(order) - len(shown)} more"))
    if choice == "b":
        fetch_and_build(a, h, order)
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\n  stopped: nothing was written")
        sys.exit(130)
