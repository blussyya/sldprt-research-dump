#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: prior-replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES EXP1680_PROOF_JSON' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$here/proof.json.xz" > "$tmp/cand.json"
for n in 1522 1529; do cat "$s/EXP$n"/proof.part*.xz | xz -dc; printf '\n'; done |
  python3 -B -c 'import json,sys;print(json.dumps(sum([json.loads(x) for x in sys.stdin if x.strip()],[])))' > "$tmp/bands.json"
cat "$s/EXP1460/native-input.cjs" "$here/prior.cjs" |
  CAND="$tmp/cand.json" OLD="$tmp/bands.json" EARLY="$5"   node - "${@:1:4}" <(xz -dc "$s/EXP1448/checked.json.xz")
