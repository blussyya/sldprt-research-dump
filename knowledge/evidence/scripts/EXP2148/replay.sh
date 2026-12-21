#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s";sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP2147/scope.py" "$s" |
    python3 -B -c 'import json,sys;print(json.dumps([x for x in json.load(sys.stdin) if x["h"][:8] in ("1c9e2d95","eeb0d04f")]))' > "$t/scope"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
    python3 -B "$d/check.py" | cmp - "$d/proof.json"
