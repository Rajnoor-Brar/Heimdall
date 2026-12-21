"""A merger for shards in a test's work dir (today's `tests/runner/test_shards_run.py`'s `CAT`, round 65 P10d5: that
file is retired, its stub kept): it concatenates its shards' outputs and sums their events."""

CAT = '''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
out = args[args.index("-o") + 1]
inputs = [a for a in args if not a.startswith("-") and a != out]
open(out, "w").write("".join(open(p).read() for p in inputs))
events = sum(json.load(open(p + ".json"))["events"] for p in inputs)
if os.path.exists(os.path.join(os.environ["HEIMDALL_WORK"], "drop_one")):
    events -= 1
json.dump({"events": events}, open(out.replace(".partial", "") + ".json", "w"))
'''
CAT_TOML = '''[tool]
category   = "merger"
executable = "{work}/tools/cat/cat.py"
status     = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "-o", "{partial:output}", "{shards}"]
'''
