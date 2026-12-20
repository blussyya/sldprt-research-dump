#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: replay.sh READER BASE_EVIDENCE LATER_EVIDENCE DUMP_FIXTURES NET_ROOT' >&2
  exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$3")
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT

xz -dc "$p/EXP1688/proof.json.xz" > "$tmp/frame.json"
xz -dc "$p/EXP1723/proof.json.xz" > "$tmp/e1723.json"
xz -dc "$p/EXP1720/proof.json.xz" > "$tmp/e1720.json"
xz -dc "$p/EXP1670/scope.json.xz" |
  python3 -B -c 'import sys,json; k={tuple(x["key"][:3]) for x in json.load(open(sys.argv[1]))["rows"]}; r=[x for x in json.load(sys.stdin) if (x["h"],x["stream"],x["frame"]) in k]; assert len(r)==len(k)==2; print(json.dumps(r))' "$tmp/e1720.json" > "$tmp/scope.json"
xz -dc "$s/EXP1448/checked.json.xz" > "$tmp/selection.json"
{ cat "$p/EXP1723/signature.cjs"; python3 -B "$p/EXP1723/archive-transform.py" "$p/EXP1709/read.cjs"; } |
  node - "$r" "$s" "$4" "$tmp/scope.json" "$tmp/frame.json" |
  python3 -B -c 'import sys,json; a=json.load(sys.stdin); print(json.dumps([{k:f[k] for k in ("h","stream","frame","config","expandedDigest","C")} for f in a]))' > "$tmp/archive.json"
{ cat "$s/EXP1460/native-input.cjs" "$p/EXP1723/signature.cjs"; python3 -B "$d/augment.py" "$p/EXP1723/current.cjs"; } |
  E1723="$tmp/e1723.json" E1720="$tmp/e1720.json" ARCHIVE="$tmp/archive.json" node - "$r" "$s" "$4" "$5" "$tmp/selection.json" |
  python3 -B "$d/bound.py"
