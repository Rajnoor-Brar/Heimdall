# 03 · Zed

**Now: the theme, the icons and two tasks.** The language plugin waits until Zed is in use (the gate of [06](06_Viability.md), 2026-12-25).

| Package | Holds | Needs |
|---|---|---|
| `editor/zed/heimdall-theme` | the theme, from `palette.toml` | nothing |
| `editor/zed/heimdall-icons` | the icons, from `icons.toml`; Zed's own for the rest | nothing |
| tasks in the work dir template | `Heimdall: check`, `Heimdall: console` | the folder trusted in Zed |

- The tasks are written as `.vscode/tasks.json`, which Zed 1.33 reads too, so one file may serve both editors. **To try first.** They call `heimdall` by its name: the file is tracked in git, and a path in it would be one machine's. Zed's shell must find it; where it does not, the terminal says so. When it is not the one in the work dir's table, `heimdall` says that itself ([01](01_Service.md) § Which Heimdall answers).
- `heimdall setup` makes the file once and then leaves it to the user. `refresh` would offer to replace it whole, so `setup.refresh` skips it, as it does `heimdall.toml`; its test compares an edited file's bytes before and after.
- `heimdall check` says each error as `path:line:col: message`, which Zed's terminal opens on Ctrl+click.
- **Checked by:** both packages installed as dev extensions in the installed Zed with a scratch `--user-data-dir`; a light and a dark theme; both tasks.

## Known, for the day the language plugin is taken up

- **Downloads,** compressed: a Rust toolchain with `wasm32-wasip2`, 153 MB; for a grammar, the `wasi-sdk` archive, 192 MB more.
- **No button beside `[cfgs.x]`:** an extension's runnables work only in a language it owns, and a code lens cannot start a task.
- **TOML itself is an extension** there, and its own server is off unless asked for. So ours says the syntax errors, unless told not to.
- **Trust:** Zed starts no language server in a folder until it is trusted.
- **A grammar** is fetched from git by commit: a `file://` address while it is made. One for `.cmnd`, none for YODA.
- **No sidebar:** its extensions cannot draw one (audit, ZD-07).
