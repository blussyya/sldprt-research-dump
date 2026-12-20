#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then exit 2; fi
here=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); n=$(realpath "$3"); t=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" >"$tmp/selection.json"
xz -dc "$t/EXP1736/net-proof.json.xz" >"$tmp/source.json"
xz -dc "$t/EXP1743/proof.json.xz" >"$tmp/roles.json"
{ sed '/^const rows=\[\],totals={};/,$d' "$t/EXP1736/read-net.cjs"
  sed '/^function tripleBits/,$d' "$t/EXP1743/check.cjs"
  cat "$here/net.inc"
} | EXP1736="$tmp/source.json" EXP1743="$tmp/roles.json" node - "$r" "$s" "$n" "$tmp/selection.json"
