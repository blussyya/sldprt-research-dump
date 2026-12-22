#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2; s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
prior=${3:-"$s/EXP2309"}
if [ "$mode" = optional ]; then
    base=${4:-"$s/EXP2311/proof.json.xz"}
    python3 -B "$d/prepare.py" "$s" "$prior" "$mode" >"$t/check.inc"
    xz -dc "$s/EXP1670/scope.json.xz" >"$t/scope"
    xz -dc "$s/EXP1688/proof.json.xz" >"$t/optional-frames"
    python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/check.inc" original >"$t/read.cjs"
    args=("$w/research" "$t/scope" "$t/optional-frames")
else
    base=${4:-"$prior/$mode.json.xz"}
    python3 -B "$s/EXP2271/make.py" "$s" >"$t/read.cjs"
    python3 -B "$d/prepare.py" "$s" "$prior" "$mode" >>"$t/read.cjs"
    python3 -B -c 'import json,lzma,sys;print(json.dumps(dict(rows=[q for q in json.load(lzma.open(sys.argv[1]))["rows"] if q["group"]==sys.argv[2] and q["sel"].get("selected") is not None])))' "$s/EXP1448/checked.json.xz" "$mode" >"$t/scope"
    if [ "$mode" = net ]; then f="$w/net-source/parts"; else [[ $mode == original ]]; f="$w/research"; fi
    args=("$f" "$t/scope")
fi
if [[ $base == *.xz ]]; then xz -dc "$base" >"$t/base"; else cp "$base" "$t/base"; fi
node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "${args[@]}" | python3 -B "$d/check.py" "$mode" "$t/base"
