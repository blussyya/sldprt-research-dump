#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
    echo 'usage: replay.sh READER BASE_EVIDENCE NET_FIXTURES LATER_EVIDENCE' >&2
    exit 2
fi
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); p=$(realpath "$4")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/check.json"
xz -dc "$p/EXP1736/net-proof.json.xz" > "$t/old.json"
{ sed '/^const rows=\[\],totals={};/,$d' "$p/EXP1736/read-net.cjs"; cat "$d/check.cjs"; } |
    EXP1736="$t/old.json" node - "$r" "$s" "$3" "$t/check.json"
