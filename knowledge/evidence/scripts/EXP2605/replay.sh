#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
S=$(dirname "$D")
if [ "$3" != original ] && [ "$3" != net ]; then exit 2; fi
WANT=$(python3 -B -c 'import json,lzma,hashlib,sys;b=lzma.decompress(open(sys.argv[1],"rb").read());assert hashlib.sha256(b).hexdigest()=="a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c";print(json.dumps(sorted(json.loads(b)),separators=(",",":")))' "$S/EXP186/atlas.json.xz")
if [ "$3" = original ]; then
  node "$D/check.cjs" "$1" "$2" "$WANT" "$3" | cmp - <(xz -dc "$D/original.json.xz")
else
  node "$D/check.cjs" "$1" "$2" "$WANT" "$3" | cmp - <(cat "$D/net.part00.xz" "$D/net.part01.xz" | xz -dc)
fi
