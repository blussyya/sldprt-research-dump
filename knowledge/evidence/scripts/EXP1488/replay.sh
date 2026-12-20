#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo 'usage: replay.sh FROZEN_READER DUMP_CHECKOUT NET_PARTS EVIDENCE_SCRIPTS' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
reader=$1
dump=$2
net=$3
s=$4
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
xz -dc "$here/edge-keys.json.xz" |
python3 -c 'import json,sys; print(json.dumps([[h,e,f,t+":"+c,n] for h,e,f,t,n,c in json.load(sys.stdin)],separators=(",",":")))' >"$tmp/pins"
{ cat "$s/EXP1460/native-input.cjs" "$here/census.cjs"; } |
  READINESS_PINS="$tmp/pins" node - "$reader" "$s" "$dump" "$net" "$tmp/membership.json"
