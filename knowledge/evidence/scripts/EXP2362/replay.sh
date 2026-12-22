#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
e=${2:-"$s/EXP2344"}
python3 -B "$s/EXP2106/scope.py" "$s" >"$t/want"
python3 -B -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["scope"]))' <"$t/want" >"$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames"
python3 -B "$s/EXP2219/patch.py" "$s" >"$t/extract.inc"
python3 -B "$s/EXP2106/inject.py" "$s" "$t" >"$t/check.cjs"
WANTED="$t/want" node "$t/check.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope" "$t/frames" |
 python3 -B "$d/check.py" "$s" "$e"
