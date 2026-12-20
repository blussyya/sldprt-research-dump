#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 4 ]; then
  echo 'usage: replay.sh READER BASE_EVIDENCE_SCRIPTS LATER_EVIDENCE_SCRIPTS DUMP_FIXTURES' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1"); base=$(realpath "$2"); later=$(realpath "$3"); dump=$(realpath "$4")
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
xz -dc "$later/EXP1670/scope.json.xz" > "$tmp/scope.json"
xz -dc "$later/EXP1688/proof.json.xz" > "$tmp/frame-proof.json"
node "$later/EXP1709/read.cjs" "$reader" "$base" "$dump" "$tmp/scope.json" "$tmp/frame-proof.json" |
    python3 -B "$here/check.py" "$later/EXP1689/proof.json.xz" "$later/EXP1715/proof.json"
