# P6 · The suites and the report

**Acceptance**
- The fast suite, then the slow suite, are each run alone at the round's last commit (work.md § The suites). Their
  counts go in `00_Plan.md`'s Progress.
- A failure is reported with its output and nothing is restored.
- ⏸ **Stop:** give the round's report and ask the developer whether to push. P7 waits for their yes.

**Check**
```
python -m pytest -q -m 'not slow'
```
```
python -m pytest -q -m slow
```

Blocked by: P1–P5

## Log
