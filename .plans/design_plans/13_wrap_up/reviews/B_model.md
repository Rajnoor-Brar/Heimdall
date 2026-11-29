# Review B: the configuration model (rounds 06, 07)

Rules: [README](README.md). Cite review A's suite counts.

## Rounds

- **06 v3 model** (`06_v3_model`): v3 as the one form; a configuration's `tools` is a chain of groups of tool tags; the model's values.
- **07 schema walk** (`07_schema_walk`): one walk checks every table of an errand file and a plot document; figure classes as data (`figure_classes.toml`). Commits: `b173eec`, and the untagged ones, among them `3622b25`, `51a0211`, `5a897af`.

## Riskiest claims, to prove or break

1. **The model changed no identity.** The golden identity file and the library key are green at every commit of rounds 06 to 11 (Notes). Check that:
   - check out the round's first and last commits in a scratch worktree (`git worktree add`), and plan the fixture work dir's configurations with both;
   - compare each point's identity.
2. **Every key the schema allows is read, and every key read is in the schema.**
   - Walk `framework/schema/run.toml` and `figure_classes.toml` against the readers (`config_model.py`, `config_chain.py`, `config_check.py`, `plot_figures.py`).
   - A key read and then ignored is a finding.
3. **The walk refuses an unknown table in the file that writes it,** imports included (`de6f5e2`). Try an unknown table in an imported file.
4. **`figure_classes.toml` and `check_figure`** apply the same rules the code applied before. Compare the old checks, from the diff, rule by rule.

## Extra sweeps

- Silent fallbacks in the config readers: a `.get(…, default)` where a missing key should be refused.
- Stale module caches: a parse cached for a whole process, read after the file changed.
