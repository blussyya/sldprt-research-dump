#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 5 ]; then
  echo 'usage: replay.sh READER EVIDENCE_SCRIPTS DUMP_ROOT NET_FIXTURES EXP1677_DIR' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
s=$2
prior=$5
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
xz -dc "$prior/proof.json.xz" > "$tmp/prior.json"
{
 cat "$s/EXP1460/native-input.cjs"
 sed '/^const scope=/,$d' "$prior/check.cjs"
 cat "$here/check.cjs"
} | OLD="$tmp/prior.json" node - "${@:1:4}" <(xz -dc "$s/EXP1448/checked.json.xz")
