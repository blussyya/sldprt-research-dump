#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
 echo 'usage: replay.sh READER EVIDENCE_SCRIPTS ORIGINAL_FIXTURES NET_FIXTURES' >&2
 exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1; s=$2; o=$3; n=$4
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$here/starting-scope.json.xz" >"$tmp/census.json"
python3 -B "$here/select.py" "$s" "$o" "$tmp/census.json" | cmp - "$here/paired-scope.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/original-ids.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
node "$here/read_net.cjs" "$r" "$n" "$tmp/original-ids.json" |
 python3 -B "$here/scan_net.py" |
 python3 -B -c 'import json,sys; D={}; P=json.load(sys.stdin)["rows"]; [D.setdefault((a[0],a[1],tuple(a[8])),a)for a in P]; print(json.dumps([D[k]for k in sorted(D)],separators=(",",":")))' | cmp - "$here/net-scope.json"
node "$here/native.cjs" "$r" "$s" "$o" "$here/paired-scope.json" | cmp - "$here/original.json"
node "$here/native.cjs" "$r" "$s" "$n" "$here/net-scope.json" | cmp - <(xz -dc "$here/net.json.xz")
python3 -B "$here/audit.py" "$here/original.json" "$here/net.json.xz" | cmp - "$here/audit.json"
