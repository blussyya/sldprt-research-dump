#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES' >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");o=$(realpath "$3");n=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/membership.json"
cat "$s/EXP1580"/header-census.part??.xz | xz -dc >"$tmp/header-census.json"
{
    node "$s/EXP1619/read_features_selector.cjs" "$r" "$o" "$tmp/membership.json" original
    node "$s/EXP1619/read_features_selector.cjs" "$r" "$n" "$tmp/membership.json" net
} | python3 -B "$here/read_header_role_features.py" "$s/EXP1619/original.json.xz" "$s/EXP1619/net.json.xz" >"$tmp/features.json"
node "$here/read_header_tail_roles.cjs" "$r" "$s" "$tmp/membership.json" "$o" "$n" |
    python3 -B "$here/check_header_tail_role_refusals.py" "$s" "$tmp/header-census.json" "$tmp/features.json" "$s/EXP1619/native-original.json.xz" "$s/EXP1619/native-net.json.xz" | cmp - <(cat "$here"/proof.part??.xz | xz -dc)
