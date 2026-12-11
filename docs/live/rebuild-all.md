---
id: live-rebuild-all
summary: --rebuild-all rebuilds every non-ready-made, non-external package in a given packages=... plan, or every installed one when packages= is omitted
affects: stack
issue: none
code: recipes/build_stack.py
---

# Rebuilding all packages (live)

## Now holds

- **`--rebuild-all`** forces a rebuild without listing package names one by one:
  - When `packages=...` is given (for instance `packages=@primary --rebuild-all`), it rebuilds every non-ready-made,
    non-external package in that planned order (including `python` and `pdfsets`), even if its stamp already matches.
  - When `packages=` is omitted (`--rebuild-all` alone), it rebuilds every non-ready-made, non-external package already
    present or failed in the prefix, plus any installed packages that need them; when nothing is installed, it prints
    `nothing is installed to rebuild` and stops instead of falling back to `core`.
- **`--rebuild all` (with a space) stays refused:** `all` is a toolkit alias, not a package name, so `--rebuild all`
  still exits with `--rebuild: no package 'all'`.

## Decisions

- **Add `--rebuild-all` as its own flag rather than special-casing `--rebuild all`.** Package-selection aliases belong to
  `packages=...`, while `--rebuild` names specific packages without risking ambiguity against aliases.

## Stable pages need

- stack: § Resuming and rebuilding gains `--rebuild-all`.
