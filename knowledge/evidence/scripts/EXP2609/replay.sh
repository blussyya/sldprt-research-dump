#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" != original ] && [ "$3" != net ]; then exit 2; fi
cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" "$S/EXP2607/$3.json.xz" "$S/EXP2608/$3.json.xz" "$S/EXP2565/$3.json.xz") <(xz -dc "$D/$3.json.xz")
