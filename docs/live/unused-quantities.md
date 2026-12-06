---
id: live-unused-quantities
summary: a quantity no configuration varies or fixes is said once and left unused, not refused; it is in no card or identity
affects: errand-file, sweeps
issue: none
code: framework/runner/config.py, framework/runner/errors.py
---

# Unused quantities (live)

## Now holds

- **A quantity no configuration uses** (2026-12-07, `config._check_used`): one of the errand file's own `[quantities.<q>]` (not an import's) that no configuration varies, fixes or picks a tool by is said once a process on stderr, and the run goes on:

  `heimdall: quantity 'jet_dr' is declared but no configuration varies or fixes it: unused this run; at <file>: [quantities.jet_dr]`

  Before, the file was refused ("declared but neither varied nor fixed: it would change nothing"), so commenting a configuration out meant commenting its quantities out too.
- **It changes nothing:** an unused quantity writes into no card and is in no point's identity, so a point's identity is the same with it declared or not. A plot set selecting by it selects no point and is left out, as any such set is (`plotdoc.trim`).
- **What is still refused:** a configuration naming a quantity the file does not declare (`points names 'pfd', which is not a [quantities.<q>] table`), a key a table does not know, and the rest of the file's checks, unchanged.
- **`errors.say_once(key, line)`:** a notice said once a process, as `say_retired` says an old name; a file read again in the same run says its notices once.

## Decisions

- **V585** A declared quantity no configuration uses is a notice, not a refusal: it changes no card and no identity, and refusing it punished commenting a configuration out. Gave up: catching a scan forgotten in a configuration by refusing the run; the notice says it before any point runs.

## Stable pages need

- `errand-file`: a quantity no configuration uses is said and left out (V585).
- `sweeps`: an unused quantity is in no point's identity.
