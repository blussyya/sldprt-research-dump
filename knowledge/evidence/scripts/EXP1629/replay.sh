#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
python3 -B - "$s/EXP1448/checked.json.xz" <<'PY' >"$tmp/membership.json"
import json,lzma,sys
d=json.load(lzma.open(sys.argv[1]))
d['rows']=[r for r in d['rows']if r['h'].startswith('118a3cb0')]
assert len(d['rows'])==1
print(json.dumps(d,separators=(',',':')))
PY
xz -dc "$s/EXP1619/original.json.xz" >"$tmp/features-original.json"
node "$here/read_gating_rf.cjs" "$1" "$3" "$tmp/membership.json" original |
 python3 -B "$here/check_rf_gating.py" "$s" "$tmp/features-original.json" >"$tmp/gating.json"
cmp "$tmp/gating.json" "$here/rf-gating-proof.json"
node "$here/check_rf_gate_native.cjs" "$1" "$s" "$3" "$tmp/gating.json" >"$tmp/gating-native.json"
cmp "$tmp/gating-native.json" "$here/rf-gating-native.json"
python3 -B "$here/propose_rf_gating.py" "$s/EXP1625" "$tmp/gating.json" "$tmp/gating-native.json" |
 cmp - "$here/rf-gating-proposed.json"
