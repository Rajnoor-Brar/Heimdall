# P10 · A site updated by `git pull` (design 19 P5, gate 3 item 6; X7)

**P10.1 The docs** (XS). `docs/live/cluster-hpc.md` gets "Updating Heimdall on a site":
- `git pull --ff-only` in its checkout, never edited on the site;
- what a pull may ask next, each the developer's to run: `heimdall utils build` if apps' sources changed (it reruns their points); `stack build` if recipes changed (`stack status` says "changed"); the venv if requirements changed (the error names the package).

D21's `site update` is said to be replaced. `sync.toml` already records the site's revision (P9.1). The client says when it differs from its own: this is built in P11.4's reading of the inbox.
- Check: `python -m pytest -q tests/runner/test_docs.py`.

**P10.2 The one push and the pull** (S).
1. On the lab PC: `git push origin main`, once (X7). Its output goes in Progress.
2. On `hpc`: `git remote set-url origin https://github.com/Rajnoor-Brar/Heimdall`; `git fetch origin`; `git status` shows no local edit; `git pull --ff-only`.
3. `git rev-parse HEAD` on `hpc` equals the pushed head.
4. `heimdall utils check Demo/jets` is ok.

- If the push is refused (not fast-forward, no credentials), stop P10.2, write the output in Issues, and go on with P11. `hpc` stays on rsync.
- Check: the above, in Progress.

Blocked by: P9. Log:
- 2026-12-06: P10.1 written in `docs/live/sync.md` (V578), `cluster-hpc.md` being at the page cap.
