---
id: live-rivet-flags
summary: [tools.<rivet>] flags: more of rivet's own command-line flags, placed before the analyses
affects: tools-rivet
---

# Rivet's flags

## Now holds

- `flags = ["--ignore-beams"]` on a rivet table puts those arguments after `-o <output>` and before the `-a` list (`tool.toml`'s `{flags}` placeholder, given by `render.options`).
- `render.checked_flags` refuses a flag that is not a string, and any flag the runner sets or checks itself (`OWNED_FLAGS`): `-o`, `-H`, `--histo-file`, `-a`, `--analysis`, `--analyses`, `-n` and `--nevts`. Their `--flag=value` and `-xVALUE` forms are refused too.
- The flags enter the identity through the argv. With no flags given, the argv, and so every existing point's identity, is what it was before.
- Shards copy the table, flags included.

## Stable pages need

- tools-rivet: `flags` beside `options`, and the refused flags.
