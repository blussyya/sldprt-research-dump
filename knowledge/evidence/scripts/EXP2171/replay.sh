#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
(cd "$s";sha256sum -c "$d/inputs.sha256" >/dev/null)
python3 -B "$s/EXP2166/scope.py" "$s" |
  python3 -B -c 'import json,sys;a=[r for r in json.load(sys.stdin) if r["h"][:8]=="4871e1a1"];assert len(a)==1;print(json.dumps(a))' > "$t/scope"
node "$d/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source/parts" "$t/scope" |
  python3 -B "$d/check.py" "$s" | cmp - "$d/proof.json"
