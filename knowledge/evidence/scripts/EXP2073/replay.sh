#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=$(realpath "$1")
S="$W/research/knowledge/evidence/scripts"; m=$2
T=$(mktemp -d); trap 'rm -rf -- "$T"' EXIT
bash "$S/EXP2043/read.sh" "$W" "$m" |
  python3 -B "$D/check.py" "$S" "$m" > "$T/roles"
bash "$D/links.sh" "$W" "$m" |
  python3 -B "$D/finish.py" "$S" "$m" "$T/roles"
