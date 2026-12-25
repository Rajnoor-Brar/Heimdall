# 02 · VS Code

Four packages, each useful alone: `heimdall` (service, sidebar), `heimdall-languages`, `heimdall-theme`, `heimdall-icons`. Floor: VS Code 1.91, which `vscode-languageclient` 12 asks for; tested on the installed version, recorded at the check.

`heimdall` is plain JavaScript with `// @ts-check`, shipped with the client's ten packages as they are, no bundler. That they load so is the phase's first check. It holds no rule of Heimdall's: it draws what the service answers.

| File | One job |
|---|---|
| `extension.js` | activation, finding `heimdall`, the client |
| `errands_view.js`, `runs_view.js` | the two trees |
| `terminal.js` | the hand-off |
| `status.js` | the two status items |

## Starting

- **Wakes** on a `.cmnd` file, or a workspace holding a `heimdall.toml` in its first three levels. A TOML file elsewhere does not wake it, and a card outside a work dir gets the card's help alone.
- **One client a Heimdall checkout,** in practice one a window. It starts at the first document of a work dir, or when the sidebar is opened. With several work dirs open, each heads its own errands and Runs in the trees.
- **Which Heimdall** is the work dir's table ([01](01_Service.md) § Which Heimdall answers); for a card outside one, the user's own settings.
- **Over Remote-SSH, the developer's daily way,** `heimdall` runs beside the files (`extensionKind: ["workspace"]`) and uses that machine's Heimdall. Themes, icons and grammars belong to the window's machine: `editor/build.py --install` installs `heimdall` here, and says which files to install there and how. The grammars are therefore a package of their own, `heimdall-languages`.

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
      Pages   Log   Folder
  Open the console here
```

### Component: an errand row

| State | Shows | A click |
|---|---|---|
| sound | name, how many configurations | opens the file |
| does not load | `✕`, the message; the hint in the tooltip | opens the file at the error |
| unsaved | as the buffer is, with `unsaved` | opens the file |

A configuration row opens the file at `[cfgs.x]`. Its buttons are Plan and Run….

### Component: a Run row

| State | Icon and tone | Text |
|---|---|---|
| live | `sync`, blue | `live · 9 of 16` |
| submitted, queued | `clock`, plain | `submitted · Slurm not asked` |
| done | `pass`, green | `done · 14:02` |
| failed, stopped | `error`, red; `debug-stop`, plain | the cause |
| lost? | `question`, yellow | `lost?` |

Opened, a row gives its pages, its log (as `heimdall log` words it, I-353) and its folder. Stopping, pausing, drawing and marking are the console's: "Open the console here" starts it in a terminal. Icons and tones are the editor's own (`ThemeIcon`, `charts.*`), so any theme works; `charts.*` never colours text.

### Every state of the view

| When | It says | And offers |
|---|---|---|
| no work dir open | This folder is not a Heimdall work dir. | Open a folder · `heimdall setup` in a terminal |
| no table for this machine | This study does not say which Heimdall to use on `lab`. | Choose |
| its path is not there | No Heimdall at `<path>`. | open `heimdall.toml` |
| no TOML plugin | TOML has no colours here: Even Better TOML gives them. | Show it |
| the base has no Python | the launcher's own message | – |
| untrusted window | Trust this window to read errands and Runs. Colours work without it. | Manage trust |
| another contract | The plugin and Heimdall differ: update the plugin / Heimdall. | the command, copied |
| reading | the last list, and the view's progress bar | – |
| the service ended | Heimdall's service stopped. | Restart · Show its log |
| no errands, no Runs | No errand in configs/ yet. / No Run yet. | `heimdall setup` · – |

The service is started again after a crash, three times in three minutes, then waits for Restart.

### Accessibility

- Every row's state is in its text and its label (`Demo/jets/03_energy_pdf, live, 9 of 16`), never in its colour or icon alone.
- VS Code's tree gives the keys: arrows, Enter opens. Every button is also a command in the palette, under `Heimdall:`.
- A refresh keeps the selection, the focus and what is open: rows have stable ids (the errand's name, the Run's path).

## Handing off

A command that reads uses one terminal a work dir, `Heimdall: <its name>`. One that acts opens a terminal of its own: VS Code cannot tell that a typed line is waiting.

- The line comes from `heimdall/command`. Plan and the console run at once; Run… is typed and waits for Enter (E6).
- **An unsaved errand:** `jets.toml has unsaved changes. The command reads the saved file.` Save and go on · Use the saved file · Cancel.
- Closing VS Code ends no Run: a Run is its overseer's.

## Status

- **A language item** on a file of a work dir: `Heimdall: checked`, `3 problems`, `not checked: the TOML is incomplete`, `not checked: service stopped`. Its detail says what was checked, and that Pythia's own reading is `heimdall check`'s.
- **A status bar item** only while a Run is live: `● 1 Run · 9 of 16`. A click opens the sidebar.
- **One notice when a Run seen live ends:** `Demo/jets/03_energy_pdf failed: 2 points.` Show log. `heimdall.notifyRunEnd` turns it off.

## Settings

| Key | Default | Says |
|---|---|---|
| `heimdall.heimdall`, `heimdall.himinbjorg` | empty | the checkout and the Himinbjorg for a card outside any work dir |
| `heimdall.codeLens` | `true` | the line over each configuration |
| `heimdall.notifyRunEnd` | `true` | a notice when a live Run ends |
| `heimdall.trace.server` | `off` | the protocol's log |

Both paths are machine-scoped. A work dir's table does name a program, so nothing starts before the window is trusted.

## Beside other plugins

- **Even Better TOML** keeps TOML's colours, format and syntax errors; when it is active the service leaves syntax errors to it. Heimdall defines no TOML language.
- **C++ and Python** stay with their own plugins. Header paths for a work dir's modules are later work (ledger, DG-09).

## Checked by

- `@vscode/test-electron` is not used: it downloads an editor. The installed VS Code is started on the fixture with `--extensionDevelopmentPath` and scratch `--user-data-dir` and `--extensions-dir`, running a test module of the extension's own.
- It needs a display. It asserts a diagnostic's line, a completion, a tree row, the typed line, an untrusted window with no child process, and two work dirs with one `A/E/R`.
- By hand, on the phase's list: over Remote-SSH from the developer's own window, a light, a dark and a high-contrast theme, a screen reader over both trees.
