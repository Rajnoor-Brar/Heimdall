#!/bin/bash
# env/devtools.sh — the dev tools' venv (V446): ruff, mypy, pytest-xdist and jsonschema, pinned by recipes/config/devtools.txt,
# in <Himinbjorg>/devtools on the base's Python, seeing the base's packages. The base and its lock are left as they are.
# Run it once a machine, with the stack loaded (source gjallarhorn.sh); again after the pins change.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
venv=${HIMINBJORG:-$HOME/Himinbjorg}/devtools
"${HEIMDALL_VENV:?source gjallarhorn.sh first}/bin/python" -m venv --system-site-packages "$venv"
"$venv/bin/python" -m pip install --timeout 60 -r "$here/recipes/config/devtools.txt"
