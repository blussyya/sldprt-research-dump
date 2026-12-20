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
python3 -B "$here/census.py" "$s" >"$tmp/scope.json"
cmp "$tmp/scope.json" <(xz -dc "$here/scope.json.xz")
python3 -B "$here/line_prefix.py" "$s" "$o" "$tmp/scope.json" original | cmp - "$here/current-lines.json"
python3 -B "$here/endpoint_scope.py" "$s" "$o" "$tmp/scope.json" "$here/current-lines.json" | cmp - "$here/endpoint-scope.json"
node "$here/endpoint_native.cjs" "$r" "$s" "$o" "$here/endpoint-scope.json" | cmp - "$here/endpoints.json"
python3 -B - "$s/EXP186/atlas.json.xz" <<'PY' >"$tmp/original.json"
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(sys.argv[1])))))
PY
node "$here/read_net.cjs" "$r" "$n" "$tmp/original.json" |
  python3 -B "$here/net.py" "$s" | cmp - "$here/net.json"
