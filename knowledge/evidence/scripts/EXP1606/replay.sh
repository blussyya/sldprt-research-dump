#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$1;s=$2;o=$3;n=$4;tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
node "$here/check_legacy_manager_header.cjs" "$r" "$s" "$tmp/membership.json" "$o" "$n" >"$tmp/proof.json"
cmp "$tmp/proof.json" "$here/legacy-manager-header-proof.json"
python3 -B "$here/propose_legacy_manager_header.py" "$s/EXP1604" "$tmp/proof.json" >"$tmp/proposed.json"
cmp "$tmp/proposed.json" "$here/legacy-manager-header-proposed.json"
python3 -B "$here/flatten.py" "$tmp/proof.json" "$tmp/proposed.json" >"$tmp/flat.json"
cmp "$tmp/flat.json" "$here/flat.json"
python3 -B "$here/map_fields.py" "$s/EXP1604/counts.json" "$tmp/flat.json" "$tmp/delta.json.xz" "$tmp/counts.json" 1606 148
cmp "$tmp/delta.json.xz" "$here/delta.json.xz"
cmp "$tmp/counts.json" "$here/counts.json"
