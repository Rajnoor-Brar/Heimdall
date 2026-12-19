#!/bin/bash
# env/overhaul.sh — the overhaul's venv (design 31, round 61 RQ1 a): the packages pinned by recipes/config/overhaul.txt,
# in <Himinbjorg>/venv3 on the base's Python, seeing the base's packages, as env/devtools.sh makes the dev venv.
# The base and its lock are left as they are. Run it with the stack loaded (source gjallarhorn.sh).
#   --sizes   resolve (pip --dry-run, nothing fetched but metadata), read each wheel's size from PyPI's JSON,
#             print the list and the sum, and fail above the 150 MB the gate allows. Nothing is installed.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
py="${HEIMDALL_VENV:?source gjallarhorn.sh first}/bin/python"
venv=${HIMINBJORG:-$HOME/Himinbjorg}/venv3
limit_mb=150
if [[ ${1:-} == --sizes ]]; then
    "$py" -m pip install --dry-run --quiet --only-binary :all: --report - -r "$here/recipes/config/overhaul.txt" \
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
"$venv/bin/python" -m pip install --timeout 60 --only-binary :all: -r "$here/recipes/config/overhaul.txt"
