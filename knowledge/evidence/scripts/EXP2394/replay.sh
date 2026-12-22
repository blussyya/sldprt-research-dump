#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster"
xz -dc "$p/EXP2271/net.json.xz" > "$t/net"
xz -dc "$p/EXP2271/original.json.xz" > "$t/original"
xz -dc "$p/EXP1605/proof.json.xz" > "$t/torus"
export NETPIN="$t/net" ORIPIN="$t/original" TORUS="$t/torus"
cat "$p/EXP1460/native-input.cjs" "$d/check.inc" |
 node - "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source/parts" "$t/roster"
