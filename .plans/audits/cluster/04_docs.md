# 04 · Docs against the code

## D1 · The image's comments name the pre-group commands · P4 · confirmed by reading · closed P3.3

`recipes/platforms/container/heimdall.def:3-4, 9` says `heimdall image build`, and `launch.sh:9, 40` says `heimdall image` and `heimdall image build`. The command is `heimdall u-env image` (`groups.py:19`). The bare name is a hidden alias until 2027-01-01 (`groups.py:3`), so these lines will be wrong in a month. **Closed when:** both say `heimdall u-env image`.

## D2 · Where module lines go · P3 · confirmed by reading · see S5 · closed P3.3 (the stable page at crystallising)

`docs/stable/setup/cluster.md` says "Module lines go in `setup_extra`"; the `[cluster] setup` key's doc says it is "what the nodes need that the login shell had". Neither says which line belongs where. **Closed when:** the setup page has S5's rule.

## D3 · The advice for another batch system changes identities · P3 · confirmed by reading · see C1 · closed P3.3 (the stable page at crystallising)

`docs/stable/setup/cluster.md`: "sized with `-D errand.threads=$SLURM_CPUS_PER_TASK`". `threads` is in the identity, so one study run in allocations of different sizes never reuses a point. **Closed when:** the advice is a fixed `threads` with `--cpus-per-task` set to match, or C1's answer.

## D4 · "Proven so far" · stays true · confirmed · closed P6.6 (live-cluster-hpc-proven; the stable page at crystallising)

The page's last line (emulated Slurm only, Way B never run) matches I-87 and the tests. Once A1 runs on the real cluster, this line is the one to rewrite, with the site's results.
