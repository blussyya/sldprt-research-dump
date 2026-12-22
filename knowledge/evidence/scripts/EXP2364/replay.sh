#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/make.py" "$s" "$d" "$mode" >"$t/inspect"
f="$w/research"
if [ "$mode" = optional ]; then
    xz -dc "$s/EXP1670/scope.json.xz" | python3 -B -c 'import json,sys;print(json.dumps([x for x in json.load(sys.stdin) if x["h"].startswith("db8a97e2")]))' >"$t/scope"
    xz -dc "$s/EXP1688/proof.json.xz" >"$t/baseline"
    python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect" original |
      sed 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' >"$t/read.cjs"
    node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope" "$t/baseline"
else
    python3 -B -c 'import json,lzma,sys;print(json.dumps(dict(rows=[q for q in json.load(lzma.open(sys.argv[1]))["rows"] if q["h"].startswith("db8a97e2")])))' "$s/EXP1448/checked.json.xz" >"$t/scope"
    node "$t/inspect" "$w/reader-7fc7a2e" "$s" "$f" "$t/scope"
fi | python3 -B "$d/check.py" "$s" "$mode"
