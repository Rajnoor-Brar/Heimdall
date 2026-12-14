# Heimdall

A framework for Monte Carlo studies in high-energy physics, and the home of the software stack it runs on. **Tools are processes, chained by a TOML:** Pythia, Herwig, Sherpa, Whizard and MadGraph, Rivet, Delphes, your own programs, and the pages drawn with matplotlib.

This folder is `$HEIMDALL`: what is authored. What it builds goes in Himinbjorg, `~/Himinbjorg`. Your studies live in **work dirs**, as many as you like.

## From nothing to a drawn page

```bash
git clone <Heimdall's URL> ~/Github/Heimdall && cd ~/Github/Heimdall
./install.sh                                       # asks where, what and how; a conda base, then the stack (hours; ready-made: minutes)
source gjallarhorn.sh                              # the environment (later: gjallarhorn)
heimdall utils build --framework                   # Heimdall's apps
heimdall u-env stack doctor                        # what the stack can do, checked
heimdall utils setup ~/Study --example jets        # a work dir, with the demo assignment
cd ~/Study && heimdall utils build                 # its Rivet plugin and module programs
heimdall run Demo/jets single                      # one point: Pythia → Rivet → ROOT, then the pages
```

The pages are in `results/Demo/jets/<R>/plots/totality/`, with an `index.html`; what to look at first: [a first run](docs/stable/start/first-run.md). On macOS or in an image: [platforms](docs/stable/setup/platforms.md), [images](docs/stable/setup/images.md).

## Where next

The docs: [docs/README.md](docs/README.md), starting with a task index and whole worked examples. `heimdall help` lists the commands, `heimdall utils explain <key>` says what any setting does, `heimdall docs` opens it all as one searchable page. Agents: [AGENTS.md](AGENTS.md).
