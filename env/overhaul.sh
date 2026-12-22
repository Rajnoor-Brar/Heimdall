#!/bin/bash
# env/overhaul.sh — Heimdall's own Python packages for a machine whose base has not got them yet: the list in
# recipes/config/base.toml ([base] pypi), in a venv on the base's Python, <Himinbjorg>/venv3, seeing the base's packages.
# The base and its lock are left as they are; `heimdall` takes the venv by $PY3. Run it with the stack loaded.
# Inside an image (heimdall --raw bash /opt/heimdall/env/overhaul.sh): <Himinbjorg>/venv-image, which `heimdall` takes there
# by itself; the image is not changed.
#   --sizes   resolve (pip --dry-run, nothing fetched but metadata), read each wheel's size from PyPI's JSON,
#             print the list and the sum, and fail above 150 MB. Nothing is installed.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
py="${HEIMDALL_VENV:?source gjallarhorn.sh first}/bin/python"
venv=${HIMINBJORG:-$HOME/Himinbjorg}/venv3
[[ -n "${HIMINBJORG_IMAGE:-}" ]] && venv=${HIMINBJORG:?}/venv-image     # inside an image: over its Python, the host's disk
limit_mb=150
wanted() { "$py" -c 'import sys, tomllib; print(*tomllib.load(open(sys.argv[1], "rb"))["base"]["pypi"], sep="\n")' \
    "$here/recipes/config/base.toml"; }
if [[ ${1:-} == --sizes ]]; then
    "$py" -m pip install --dry-run --quiet --only-binary :all: --report - -r <(wanted) \
        | "$py" -c '
import json, sys, urllib.request
report, limit, total = json.load(sys.stdin), float(sys.argv[1]), 0
for item in report["install"]:
    name, version = item["metadata"]["name"], item["metadata"]["version"]
    url = item["download_info"]["url"]
    meta = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60))
    size = next(f["size"] for f in meta["urls"] if f["url"] == url)
    total += size
    print(f"{name:28} {version:12} {size / 1e6:8.2f} MB")
print(" " * 37, f"sum {total / 1e6:8.2f} MB (limit {limit:.0f} MB)")
sys.exit(0 if total / 1e6 <= limit else 1)
' "$limit_mb"
    exit
fi
"$py" -m venv --system-site-packages "$venv"
"$venv/bin/python" -m pip install --timeout 60 --only-binary :all: -r <(wanted)
