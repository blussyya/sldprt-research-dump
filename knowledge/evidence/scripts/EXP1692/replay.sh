#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 7 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ROOT_FIXTURES Original|Net EXP1686_FRAME_JSON EXP1686_DELTA_JSON PROOF_XZ' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; root=$3; group=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [ "$group" = Original ]; then
  printf '[]\n' > "$tmp/excluded.json"
elif [ "$group" = Net ]; then
  xz -dc "$s/EXP186/atlas.json.xz" |
     python3 -B -c 'import json,sys; print(json.dumps(sorted(json.load(sys.stdin))))' > "$tmp/excluded.json"
else
  exit 2
fi
node "$s/EXP1604/read_rf.cjs" "$r" "$root" "$tmp/excluded.json" |
  node "$here/read.cjs" "$r" "$group" "$5" |
  python3 -B "$here/audit.py" "$group" > "$tmp/proof.json"
cmp "$tmp/proof.json" <(xz -dc "$7")
if [ "$group" = Original ]; then
  python3 -B "$here/preserve.py" "$s" "$tmp/proof.json" "$6" "$tmp/delta.json" | cmp - "$here/preserve.json"
  cmp "$tmp/delta.json" <(xz -dc "$here/delta.json.xz")
fi
