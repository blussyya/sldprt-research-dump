#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
r=$(realpath "$1"); s=$(realpath "$2"); f=$(realpath "$3")
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
if [[ "$4" == original ]]; then
  python3 -B "$d/scope.py" "$s" original "$5" >"$t/scope.json"
else
  python3 -B "$d/net-scope.py" "$s" "$f" >"$t/scope.json"
fi
node "$d/native.cjs" "$r" "$s" "$f" "$t/scope.json"
