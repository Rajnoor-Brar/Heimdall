# 03 · Zed

Zed gets the same errors, completion, hover and definitions, from the same service. It gets no sidebar: its extensions cannot draw one (audit, ZD-07).

| VS Code has | Zed's way |
|---|---|
| diagnostics, completion, hover, definition, symbols, quick fixes | the service, as it is |
| the line over a configuration | a runnable beside `[cfgs.x]`: Plan; Run… |
| the Errands tree | the outline and the project's symbols |
| the Runs tree, the status bar | the console: a task `Heimdall: console` opens `heimdall --console` in a terminal |
| typed, not run (E6) | a task always runs, so no task starts a Run: Run… opens the console |

## Packages

Zed takes a theme, an icon theme and languages as separate extensions.

| Package | Holds | Needs |
|---|---|---|
| `editor/zed/heimdall` | languages `Pythia Card` and `YODA`; the service on `TOML` and `Pythia Card`; tasks; about 60 lines of Rust that name the command | the `wasm32-wasip2` target, the `wasi-sdk` (E5) |
| `editor/zed/heimdall-theme` | the theme, from `palette.toml` | nothing |
| `editor/zed/heimdall-icons` | the icons, from `icons.toml` | nothing |

- **Finding `heimdall`:** `lsp.heimdall.binary.path` in Zed's settings, else the worktree's `which("heimdall")`. Nothing is downloaded.
- **Beside Taplo or Tombi:** ours is a second server on `TOML`. told by `initialize` that the client is Zed, ours leaves syntax errors to the other, unless the setting `lsp.heimdall.settings.toml_syntax` is `true`.
- **Quiet elsewhere:** in a folder that is no work dir the service answers nothing, and forks nothing.
- **Tree-sitter grammars** for `.cmnd` and YODA live in `editor/zed/grammars/`, named in the manifest by this repository, a commit and a `path`. Both are written for the same corpus as the TextMate ones ([04](04_Look.md)).

## Remote

Zed runs servers and tasks beside the remote files, so the remote machine's Heimdall answers. Checked over SSH before the phase closes.

## Checked by

- The grammars: the corpus parsed with no `ERROR` node, and the scopes of each line compared with the TextMate grammar's.
- The packages: installed as dev extensions in Zed 1.31 with a scratch `--user-data-dir`; by hand, the phase's list: a misspelt key, a card warning, a definition into an import, a task, a light and a dark theme.
