# 02 · VS Code

Three packages, each useful alone: `heimdall` (languages, service, sidebar), `heimdall-theme`, `heimdall-icons`. Floor: VS Code 1.91, which `vscode-languageclient` 12 asks for; tested on 1.141.

`heimdall` is plain JavaScript with `// @ts-check`, bundled by esbuild into one file. It holds no rule of Heimdall's: it draws what the service answers.

| File | One job |
|---|---|
| `extension.js` | activation, finding `heimdall`, the client |
| `errands_view.js`, `runs_view.js` | the two trees |
| `terminal.js` | the hand-off |
| `status.js` | the two status items |

## Starting

- **Wakes** on a `.cmnd` file, or a workspace holding a `heimdall.toml` in its first three levels. A TOML file elsewhere does not wake it.
- **One client a window.** It starts at the first document of a work dir, or when the sidebar is opened. With several work dirs open, each heads its own errands and Runs in the trees.
- **`heimdall` is found** in this order: the setting `heimdall.command`, `$HEIMDALL/framework/bin/heimdall`, `PATH`.
- **Over Remote-SSH** the extension runs beside the files (`extensionKind: ["workspace"]`), so it uses that machine's Heimdall.

## The sidebar

```
HEIMDALL · fixture                    [refresh]
▾ ERRANDS
  ▾ Demo/jets                    13 configurations
      pdf            4 points · a plain run's
      energy_pdf    16 points            [plan] [run…]
  ✕ Demo/herwig     unknown key 'evnts'
▾ RUNS
  ● Demo/jets/03_energy_pdf      live · 9 of 16
  ✓ Decay/decay/01_single        done · 14:02
  ✕ Demo/herwig/01_lo            failed · 2 points
      ▸ Points   ▸ Pages   Log   Folder
```

### Component: an errand row

| State | Shows | A click |
|---|---|---|
| sound | name, how many configurations | opens the file |
| does not load | `✕`, the message; the hint in the tooltip | opens the file at the error |
| unsaved | as the buffer is, with `unsaved` | opens the file |

A configuration row opens the file at `[cfgs.x]`. Its buttons are Plan and Run…; its menu adds Check, Copy command, Copy name.

### Component: a Run row

| State | Icon and tone | Buttons |
|---|---|---|
| live, waiting | `sync`, blue, with `done of all` | Watch, Log |
| queued | `clock`, plain | Watch |
| done | `pass`, green | Pages, Log |
| failed, stopped | `error`, red; `debug-stop`, plain; the cause beside it | Log, Run again… |
| lost? | `question`, yellow | Log, Run again… |

The menu holds the rest of the service's `acts`: Pause…, Stop…, Draw…, Report…, Mark…. An act that waits for Enter ends in `…`. Icons and tones are the editor's own (`ThemeIcon`, `charts.*`), so any theme works. Opened, a Run lists its points with failed ones first, its drawn pages (opened by VS Code) and its log.

### Every state of the view

| When | It says | And offers |
|---|---|---|
| no work dir open | This folder is not a Heimdall work dir. | Open a folder · `heimdall setup` in a terminal |
| `heimdall` not found | Heimdall was not found on this machine. | Choose its path |
| the base has no Python | the launcher's own message | – |
| untrusted window | Trust this window to read errands and Runs. Colours work without it. | Manage trust |
| another contract | The plugin and Heimdall differ: update the plugin / Heimdall. | the command, copied |
| reading | the last list, and the view's progress bar | – |
| the service ended | Heimdall's service stopped. | Restart · Show its log |
| no errands, no Runs | No errand in configs/ yet. / No Run yet. | `heimdall setup` · – |

The service is started again after a crash, three times in three minutes, then waits for Restart.

### Accessibility

- Every row's state is in its text and its label (`Demo/jets/03_energy_pdf, live, 9 of 16`), never in its colour or icon alone.
- VS Code's tree gives the keys: arrows, Enter opens, the menu key acts. Every button is also a command in the palette, under `Heimdall:`.
- A refresh keeps the selection, the focus and what is open: rows have stable ids (the errand's name, the Run's path).

## Handing off

One terminal a work dir, named `Heimdall: <its name>`, its folder the work dir's.

- The line comes from `heimdall/command`. Which run at once and which wait is E6.
- **An unsaved errand:** `jets.toml has unsaved changes. The command reads the saved file.` Save and go on · Use the saved file · Cancel.
- A terminal at work is not typed into: another is opened.
- Closing VS Code ends no Run: a Run is its overseer's.

## Status

- **A language item** on a file of a work dir: `Heimdall: checked`, `3 problems`, `not checked: the TOML is incomplete`, `not checked: service stopped`. Its detail says what was checked, and that Pythia's own reading is `heimdall check`'s.
- **A status bar item** only while a Run is live: `● 1 Run · 9 of 16`. A click opens the sidebar.
- **One notice when a Run seen live ends:** `Demo/jets/03_energy_pdf failed: 2 points.` Show log. `heimdall.notifyRunEnd` turns it off.

## Settings

| Key | Default | Says |
|---|---|---|
| `heimdall.command` | empty | the path to `heimdall`, when it is not found |
| `heimdall.codeLens` | `true` | the line over each configuration |
| `heimdall.notifyRunEnd` | `true` | a notice when a live Run ends |
| `heimdall.trace.server` | `off` | the protocol's log |

`heimdall.command` is machine-scoped: a workspace cannot name a program to run.

## Beside other plugins

- **Even Better TOML** keeps TOML's colours, format and syntax errors; when it is active the service leaves syntax errors to it. Heimdall defines no TOML language.
- **C++ and Python** stay with their own plugins. Header paths for a work dir's modules are later work (ledger, DG-09).

## Checked by

- `@vscode/test-electron` is not used: it downloads an editor. The installed VS Code is started on the fixture with `--extensionDevelopmentPath` and scratch `--user-data-dir` and `--extensions-dir`, running a test module of the extension's own.
- It needs a display. It asserts a diagnostic's line, a completion, a tree row, the typed line, an untrusted window with no child process, and two work dirs with one `A/E/R`.
- By hand, on the phase's list: over Remote-SSH, a light, a dark and a high-contrast theme, a screen reader over both trees.
