---
id: fresh-machine
summary: from a clone to a working Heimdall on a new machine: what you need, the build, a first work dir, the checks
code: install.sh, recipes/engine/install.py, recipes/engine/build_stack.py, gjallarhorn.sh, framework/core/offices/setup.py
---

# A fresh machine

## What you need

**On this page:** [What you need](#what-you-need) · [Build](#build) · [A first work dir](#a-first-work-dir)

`git`, `curl` or `wget` (to fetch pixi's Python when none will do), and `python3` 3.11 or newer (3.9 with `tomli`; `./install.sh` finds one, or fetches pixi's: [cluster](cluster.md)). No sudo and no compilers: the conda base brings them. About 60 GB free for a whole stack, and hours of build time (ROOT alone takes 1–2 h), or minutes taken ready-made.

TeX for the summary, reports and sheet figures: Heimdall's own TeX Live (`python3 recipes/texlive.py install`, about 45 MB fetched, 200 MB installed), or the OS's with latexmk and LuaTeX (on Ubuntu, `latexmk`, `texlive-luatex`, `texlive-latex-recommended` and `-extra`); pdflatex alone serves, said. The doctor's `tex` rows say what is missing ([documents](../internals/documents.md#the-tex)).

Per platform: [platforms](platforms.md). In an image: [images](images.md). On a cluster: [cluster](cluster.md).

## Build

```bash
git clone <Heimdall's URL> ~/Github/Heimdall && cd ~/Github/Heimdall
./install.sh                                          # where, what, how; a summary; then b(uild), d(ry run), s(ave)
source gjallarhorn.sh                                 # the environment, in bash (any shell: ./launch.sh)
heimdall utils build --framework                            # Heimdall's apps, into Himinbjorg's apps/
heimdall u-env stack doctor                                       # what every package can do, checked
```

The installer asks where Himinbjorg goes (the folder that holds it; it is always named `Himinbjorg`), a toolkit or tools, whether to take what conda-forge carries ready-made (minutes, not hours), and each package's release where there are several (the proven one by default); then it shows what will be built, its size and time, and saves the answers into Himinbjorg's `machine.toml`, so `./install.sh --yes` reruns them asking nothing.

It can also build an Apptainer image, or install from one: [images](images.md). Which toolkit: [toolkits](toolkits.md). What the build does and how it resumes: [stack](stack.md). Start a long build detached (`setsid nohup … < /dev/null &`), or a session's end kills it.

Everything goes in Himinbjorg, `~/Himinbjorg` (`$HIMINBJORG`, or `machine=`), outside git.

## A first work dir

```bash
heimdall utils setup ~/Github/My-Study --assignment Jets --git
gjallarhorn My-Study && heimdall utils build
heimdall run Jets/jets --plan
```

Then: [first-run](../start/first-run.md). A folder must be empty, a work dir to complete, or a fresh git repository (only `.git/` and a hosting site's README, LICENSE, `.gitignore`); any other needs `--adopt`.

A repository's own `README.md` and `CLAUDE.md` are kept (Heimdall's guide goes in `HEIMDALL.md`), its `.gitignore` gains a marked block, and `--git` commits only what was added (`--git=new` in a nested repository). `--example jets` adds a working assignment to run first. It fetches what `datasets.toml` lists.

`--refresh` shows, as a diff, each framework-written file (the Makefile, `.vscode/`, Heimdall's README.md and CLAUDE.md) that differs from today's template, and writes it (asked, unless `--yes`); the user's files are never touched. A template edit changes what every new work dir gets.

Verify: [verify](verify.md).
