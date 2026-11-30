# Implementation Notes

Each decision made off the plan: its date, step, why and where.

- 2026-11-30, P1.1: the count found one file, a config in work dir 1 (untracked, one folder deeper than the 2026-11-29 count looked), setting `library = "only"`. By the stop rule the step was blocked; the developer ordered the round built and that one line rewritten to `"fill_only"`, the file backed up first and `heimdall check`ed before and after.
