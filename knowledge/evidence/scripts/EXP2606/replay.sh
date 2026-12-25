#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" = original ]; then
  cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" "$D/windows.json.xz") <(xz -dc "$D/original.json.xz")
  cmp <(python3 -B "$D/check_short.py" "$S" "$1" "$2" "$3" "$S/EXP2567/original.json.xz" "$S/EXP2570/original.json.xz" "$S/EXP2581/original.json.xz" "$S/EXP2585/original.json.xz" "$S/EXP2586/original.json.xz" "$D/windows.json.xz") <(xz -dc "$D/original-short.json.xz")
elif [ "$3" = net ]; then
  cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" "$D/windows.json.xz") <(cat "$D/net.part00.xz" "$D/net.part01.xz" | xz -dc)
else
  exit 2
fi
