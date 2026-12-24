#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" != original ] && [ "$3" != net ]; then exit 2; fi
cmp <(python3 -B "$D/check.py" "$S" "$1" "$2" "$3" "$S/EXP2534/$3.json.xz" "$S/EXP2536/$3.json.xz" "$S/EXP2537/$3.json.xz" "$S/EXP2539/$3.json.xz" "$S/EXP2540/$3.json.xz" "$S/EXP2542/$3.json.xz" | python3 -B -c 'import sys;sys.stdout.buffer.write(sys.stdin.buffer.read().rstrip(b"\n"))') <(xz -dc "$D/$3.json.xz")
