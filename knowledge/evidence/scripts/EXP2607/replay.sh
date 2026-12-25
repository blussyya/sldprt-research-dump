#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" = original ]; then
  cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" "$S/EXP2606/original.json.xz" "$S/EXP2565/original.json.xz") <(xz -dc "$D/original.json.xz")
elif [ "$3" = net ]; then
  cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" <(cat "$S/EXP2606/net.part00.xz" "$S/EXP2606/net.part01.xz") "$S/EXP2565/net.json.xz") <(xz -dc "$D/net.json.xz")
else
  exit 2
fi
