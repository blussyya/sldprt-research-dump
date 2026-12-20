#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
reader=$(realpath "$1"); s=$(realpath "$2"); original=$(realpath "$3")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 -B "$here/select.py" "$s/EXP1675" >"$tmp/scope.json"
node "$here/read.cjs" "$reader" "$original" "$tmp/scope.json" |
    python3 -B "$here/verify.py" "$s" "$original" "$tmp/scope.json"
