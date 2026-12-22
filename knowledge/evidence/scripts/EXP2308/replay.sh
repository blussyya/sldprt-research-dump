#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1")
s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$s/EXP2300/original.json.xz" >"$t/roster"
pin="$t/roster"
cmp "$s/EXP2303/proof.json" "$d/prior.json"
python3 -B - "$s/EXP2306/proof.json" "$d/prior-e2306.json" <<'PY2'
import json,sys
allRows,prior=(json.load(open(p)) for p in sys.argv[1:3])
assert [row for row in allRows if row["h"] == prior["h"] and row["edge"] == prior["edge"]] == [prior]
PY2
python3 -B "$d/select.py" "$pin" >"$t/scope"
python3 -B "$d/make.py" "$s" "$d" >"$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" |
 python3 -B "$d/check.py" "$s" "$d/cohort.json"
