#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$1" != original ] && [ "$1" != net ]; then exit 2; fi
cmp <(python3 -B "$D/check.py" "$1" "$S/EXP2592/$1.json.xz" "$S/EXP2528/$1.json.xz" "$S/EXP2529/$1.json.xz" "$S/EXP2530/$1.json.xz" | python3 -B -c 'import sys;sys.stdout.buffer.write(sys.stdin.buffer.read().rstrip(b"\n"))') <(xz -dc "$D/$1.json.xz")
