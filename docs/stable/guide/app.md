---
id: app
summary: the console that heimdall opens: its pages, how a command is filled in and run, following a Run, the keys, [ui]
code: framework/core/ui, framework/schemas/ui_commands.toml, framework/schemas/defaults/ui.toml, framework/core/cli/app.py
---

# The app

```sh
heimdall                 # opens it, in a work dir or out of one
heimdall -c watch        # on the newest live Run
heimdall -c show Demo/jets   # on a command's page, its form filled in; one that only tells is run too
```

It shows the Runs, and runs `heimdall`'s own commands: the line it will run is always on the page, and `y` copies it. It holds nothing of its own, so closing it stops no Run and no [job](watching.md#a-long-action-its-job), and any number may be open.

## The pages

| Page | For |
|---|---|
| **Run** | choose an errand file, a configuration and settings; plan it; launch it |
| **Runs** | the Runs this machine knows, Current and Past; what to do with one |
| **Watch** | one Run as it goes: its foremen, points and log |
| **Jobs** | drawing, building, archiving and the like: how far each is, what it says; `s` stops it |
| **Results** | draw, measure, rank, report, overlay |
| **Records** | look into a Run, compare it, mark it, reproduce it, clean up |
| **Library** | each assignment's shared points: how many, their size, how many no Run uses, when last verified |
| **Sites** | other machines: is one there, what is fetched and what is pushed |
| **Work dir**, **Machine** | setting up, building, checking |

`[` and `]` go from page to page, and `ctrl+p` finds any command by its name.

## Run

The errands are a tree at the left, then the errand's configurations and the chosen one's settings, each with where its value comes from. `enter` on a setting writes the `-D` that changes it for this launch. `p` shows the plan, and `r` launches the Run and opens Watch on it.

## A command's form

- **An argument** has a field: type into it, or choose from the list beside it. One that takes several has `− N +`, for N fields.
- **Set words** (`stages`, `keep`, `log-intensity`) are chips to turn on and off.
- **Options** take a value and **flags** do not; each stands in its own row, and a chosen one stays lit. A lit option left blank does not run.
- `x` runs the line, `e` edits it as text, `i` turns between what the command is for and its output.

A command that deletes or builds says so first, and waits for `Do it`.

A long action (`draw`, `report`, `build`, `library verify`, `archive`, …) runs as a job: leave the page or the console, and it goes on.

## Library

The table's chosen assignment has its points below. `v` verifies, `a` adopts a Run's points, `p` prunes those no Run uses, `z` archives the assignment, `u` reinstates an archive. Each says first what it would change; `Do it` does it. `esc` goes back to the points.

## Watch

Each foreman is a card ([what a foreman is](watching.md)), with a section for each task it runs and a row for each tool.

- **At the left** the time taken and the time left; **at the right** the point's place, the tool, what it does, its rate and its count.
- **`f`** shows the foremen, **`o`** the points, **`g`** the staff's log.
- **`l`**, or `enter` on a worker or a point, opens that task's logs; there `+` and `-` change how grave a line must be.
- **`m`** says how each number was made. The app works out none itself.
- **`s`** stops, **`p`** pauses, **`r`** resumes, **`c`** cancels the chosen task. What ends something asks first. `k` kills, once a stop was asked.

A foreman not heard from is marked `unheard`, with for how long.

## Keys everywhere

| Key | Does |
|---|---|
| `↑` `↓`, `enter` | choose, take |
| `tab`, `esc` | the next part; out of a field, or back |
| `/` | find in a list |
| `+` `-` | more or less shown on Watch |
| `t`, `W` | light or dark; another work dir |
| `?` | the keys of this page |
| `q`, `d`, Ctrl-C | leave |

## Its settings

`machine.toml`'s `[ui]`:

```toml
[ui]
open    = "auto"      # the first page: runs, run, or auto (Runs when one is live, else Run)
theme   = "light"     # or "dark"
density = "normal"    # how much Watch shows: compact, normal or full
refresh = 1.0         # seconds between two looks at a live Run
```

Without a terminal, or as `heimdall -p …`, the same facts come as lines; `heimdall -d …` puts them in a panel in the terminal: [every day](../start/everyday.md).
