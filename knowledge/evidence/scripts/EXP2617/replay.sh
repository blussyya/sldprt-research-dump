#!/usr/bin/env bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
python3 -B "$D/check.py" "$D/.." "$1" "$2" | python3 -c 'import sys,lzma;sys.stdout.buffer.write(lzma.compress(sys.stdin.buffer.read(),preset=9))' > "$D/net.json.xz"
