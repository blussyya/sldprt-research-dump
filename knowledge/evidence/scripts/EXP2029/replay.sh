#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); m=$2; s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$s" "$m" >"$t/inspect.inc"
case "$m" in
original)
  export RESIDUAL="$t/residual.ndjson" RESIDUAL_SHA=00685cc3624222b26dba03a5d1f4e0ae5ac0645785fb08a77e4a85a3622d499c
  xz -dc "$s/EXP1969/residual.ndjson.xz" >"$RESIDUAL"
  xz -dc "$s/EXP1670/scope.json.xz" | python3 -B -c 'import json,sys; a=[v for v in json.load(sys.stdin) if v["h"].startswith("3c4752f1") and (v["stream"],v["frame"])==(0,0)]; assert len(a)==1; print(json.dumps(a))' >"$t/scope.json"
  xz -dc "$s/EXP1688/proof.json.xz" >"$t/frames.json"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/inspect.inc" original |
     sed 's/counts.verifiedFrames===289/counts.verifiedFrames===1/' >"$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$t/scope.json" "$t/frames.json" >"$t/result.json"
  ;;
net)
  xz -dc "$s/EXP1448/checked.json.xz" >"$t/net-roster.json"
  python3 -B "$d/net-tail.py" "$s/EXP1759/net-tail.inc" >"$t/net-tail.inc"
  python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/inspect.inc" net "$t/net-tail.inc" >"$t/read.cjs"
  node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/net-source/parts" "$t/net-roster.json" >"$t/result.json"
  ;;
*) exit 2;;
esac
python3 -B "$d/check.py" "$m" "$t/result.json"
