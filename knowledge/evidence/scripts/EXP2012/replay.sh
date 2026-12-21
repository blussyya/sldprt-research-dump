#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
r=$(realpath "$1");s=$(realpath "$2");orig=$(realpath "$3");net=$(realpath "$4")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
xz -dc "$d/scope.json.xz" > "$t/scope.json"
python3 -B - "$s/EXP186/atlas.json.xz" "$t/originals.json" <<'PY'
from pathlib import Path
import lzma,json,sys
p,q=map(Path,sys.argv[1:])
q.write_text(json.dumps(sorted(json.loads(lzma.decompress(p.read_bytes()))),separators=(",",":")))
PY
node "$s/EXP1586/read_original.cjs" "$r" "$orig" "$t/scope.json" |
  python3 -B "$d/original-candidates.py" "$s" "$t/scope.json" > "$t/candidates.json"
node "$d/check-native.cjs" "$r" "$s" "$orig" "$t/candidates.json" > "$t/native-original.json"
python3 -B "$d/adjacent-input.py" "$t/candidates.json" > "$t/adjacent-input.json"
node "$d/check-adjacent.cjs" "$r" "$s" "$orig" "$t/adjacent-input.json" > "$t/adjacent.json"
node "$d/check-offsets.cjs" "$r" "$s" "$orig" "$t/candidates.json" > "$t/offsets.json"
node "$s/EXP1586/read_net.cjs" "$r" "$net" "$t/originals.json" |
  python3 -B "$d/net-candidates.py" "$s" > "$t/net-candidates.json"
node "$d/check-native.cjs" "$r" "$s" "$net" "$t/net-candidates.json" > "$t/native-net.json"
python3 -B "$d/summarize.py" "$t/native-original.json" "$t/native-net.json" "$t/adjacent.json" "$t/offsets.json" "$t/net-candidates.json" |
    cmp - "$d/proof.json"
