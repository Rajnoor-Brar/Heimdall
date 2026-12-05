# Slurm: `[cluster]`, `heimdall cluster`, the array and its record

| # | Touch point | Assumes | Changed by | A test that fails today once built |
|---|---|---|---|---|
| S1 | `cli.py:106-131` (`RUN_ONLY`, `_to_slurm`), `:140-210` (`cmd_cluster`, its status and cancel) | `heimdall cluster` is the command; `run` on a login node becomes it | P1.2: `run --with slurm`, `[run] with`; `cluster` a hidden alias saying its new spelling | `test_cluster` rewritten: `run --with slurm` submits; `cluster` says its new spelling |
| S2 | `cli_parse.py:142` (`--here` help), `:449-470` (`cluster`'s parser), `:561` | the options live on `cluster` | P1.2: `--status`, `--cancel`, `--probe`, `--force` on `run --with slurm` | the parser test |
| S3 | `cluster.py:1-60` (docstring, `SQUEUE`), `:75-95` (`settings`, `job_settings`), `:117-142` (the script; the array `:140-142`) | an array task runs one point (`--points`) | P5: workers take points (and shards) from a shared queue; `spread`; the chain pre → workers → finish | `test_slurm_workers` |
| S4 | `cluster.py:158-163` (`FINISH`, `finish_stages`), `:352` | the finish job runs combine | P5: the finish job runs `merge_left` and the later stages | `test_slurm_workers -k finish` |
| S5 | `cluster.py:234-247` (`cpus`, round 45's weighted terms) | a job runs one point | P5: a worker's CPUs are its share of the mix | `test_slurm_workers -k cpus` |
| S6 | `cluster.py:180-199` (`base`, `_stamp`, `latest`), `:353` (`jobs.toml`'s `keep`) | a submission is a folder with `jobs.toml` | P5: the record holds workers, the mix and the chain; P6.4 reads it in `runs` | `test_slurm_workers -k record` |
| S7 | the three `squeue` parsers: `cluster.py:224` (`active`), `:441-442` (`states`), `cluster_probe.py:232` (`_squeue`) | three forms of one call (audit S3) | P5: one parser | `test_cluster -k squeue` |
| S8 | `cluster.py:275-310` (`refusals`, round 45's `live_submission`) | one submission live at a time per Run | kept; P5 extends it to workers | — |
| S9 | `config.py:194` (`_cluster_rules`), `config_check.py:1, 66-82`, `config_model.py:287` (`Configuration.cluster`) | `[cluster]` and `[cluster.pre|finish|build]` | P1.2: `[slurm]` and its sub-tables, `[cluster]` read until 2027-01-01; `scheduler` refused | `test_cluster -k table_alias` |
| S10 | `site.py:7, 26-60` (`role`, `login_cores`, `machine_cluster`) | machine.toml's `[cluster]` makes a login node | P1.2 | `test_site` rewritten |
| S11 | `cluster_probe.py:1, 14, 38-41, 206-217` | `heimdall cluster --probe` | P1.2: `run --with slurm --probe` | `test_cluster_probe` rewritten |
| S12 | `cli_runs.py:38, 329-330, 383-384` | a submission's entry says `heimdall cluster` | P1.2, P6.4 | `test_runs` |
| S13 | `docs.py:138-139` (`settings-cluster`) | the reference page `settings/cluster.md` | P1.2: `settings/slurm.md` | `test_docs` |
| S14 | `image.py` (one line), `cli_parse.py:561` | `[cluster] image` | P1.2 (the name), P12 (the image) | — |

Tests: `test_cluster.py` (26), `test_site.py` (12), `test_cluster_probe.py` (4), `tests/integration/test_cluster_emulated.py` (3).
