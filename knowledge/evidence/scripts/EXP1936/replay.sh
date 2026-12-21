#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$d/inject.py" "$s" "$d" > "$t/read.cjs"
node "$t/read.cjs" "$1" "$s" "$3" "$t/scope" "$t/frames" | python3 -B "$d/audit.py" "$s"
