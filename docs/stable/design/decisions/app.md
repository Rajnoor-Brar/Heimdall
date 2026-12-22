---
id: decisions-app
summary: why the app and the watcher are as they are: numbers written by the staff, pages by what you work on, commands as lines, layout, colour, keys
---

# Decisions: the app

What holds: [the app](../../guide/app.md), [how it is made](../../internals/views.md). What it replaced: [watching](watching.md).

- **V672** `run --wait` and `runs -w --plain` print the same lines: each change, and the Run's line once a minute.
- **V674** The list of Runs is read from the registered work dirs' records, not from a registry of its own; an AER may be named by a unique tail.
- **V678** A foreman that said goodbye is `gone`; only one that did not is `lost`.
- **V679** The app keeps the prototype's styles, themes and formatting. Its frame, left out at first, came with V734.
- **V681** `l` opens the logs of what is chosen, at every level; elsewhere it folds the staff's.
- **V734** The rail is by what you work on, nine pages, every other command on its page and under `ctrl+p` (the developer's). Gave up: an entry a command.
- **V735** `heimdall` opens on Runs when one is live, else on Run; `[ui] open` fixes it.
- **V736** Three densities on `+` and `-`, each showing more; the layout follows the window. Gave up: five, with tall and short, in a panel.
- **V737** The app writes no preference: `[ui]` in `machine.toml` is yours to edit, and keys last for the session.
- **V738** The app deletes no Run, as no command does.
- **V739** The app does its work by running the `heimdall` command whose line it shows, and by asks. It opens no socket and works out no number: the staff write each with its method.
- **V740** A launch is watched by the name its command prints, never as "the newest Run": two apps at once had one stop the other's.
- **V741** A foreman counts finished tasks and failed tries; a failed point is the header's to say, since a try may be made again.
- **V742** A Run that ends stays the chosen one; the choice never passes to its neighbour.
- **V743** Panels stand one over the other in a frame of at most 150 columns; Run's three lists alone stand beside each other (the developer's).
- **V744** Options and flags are apart, lit ones keep their values, a set of words is chips, and an argument that repeats has a field each (the developer's).
- **V745** Each command has an About, held to the parser by a test. Gave up: descriptions beside the parser, which would drift.
- **V746** A refresh lays the screen out only when a size changes, and a list keeps the old until the new is read: rebuilding flickered.
- **V747** What a running tool does is a word its folder gives (`[tool] doing`), in no identity.
