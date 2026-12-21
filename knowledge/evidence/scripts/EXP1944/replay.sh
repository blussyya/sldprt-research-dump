#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$2"); t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$d/inject.py" "$s/EXP1589/read.cjs" "$s/EXP1943/cells.inc" "$d/circle.inc"; } |
    node - "$1" "$s" "$3" "$4" "$t/roster" | python3 -B "$d/audit.py" "$s" "${@:5}"
