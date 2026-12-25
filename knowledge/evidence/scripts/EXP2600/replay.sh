#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" != original ] && [ "$3" != net ]; then exit 2; fi
cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" "$S/EXP2598/$3.json.xz" "$D/windows.json") <(xz -dc "$D/$3.json.xz")
cmp <(python3 -B "$D/check_alias.py" "$S" "$1" "$2" "$3" "$S/EXP2544/$3.json.xz" "$S/EXP2538/$3.json.xz" "$S/EXP2542/$3.json.xz") <(xz -dc "$D/$3-aliases.json.xz")
