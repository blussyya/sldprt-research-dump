#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
w=$(realpath "$1")
p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
for g in original net; do
 if [ "$g" = original ]; then
  dir="$w/research"
  scope="$d/scope.json"
 else
  dir="$w/net-source/parts"
  scope="$d/net-scope.json"
 fi
 node "$d/read.cjs" "$w/reader-7fc7a2e" "$dir" "$scope" |
  python3 -B "$d/check.py" "$p" "$g" "$scope" | cmp - "$d/$g-proof.json"
done
