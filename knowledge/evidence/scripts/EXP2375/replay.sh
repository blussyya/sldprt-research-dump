#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); mode=$2
s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 -B "$d/build.py" "$s" "$d" "$t"
if [[ $mode == original ]]; then
  f="$w/research"
  node "$s/EXP1586/read_original.cjs" "$r" "$f" "$s/EXP2115/component-scope.json" |
    python3 -B "$t/original.py" "$s" test >"$t/candidates"
else
  [[ $mode == net ]]; f="$w/net-source/parts"
  python3 -B - "$s" <<'PY' > "$t/originals.json"
from pathlib import Path
import json,lzma,sys
print(json.dumps(sorted(json.load(lzma.open(Path(sys.argv[1])/'EXP186/atlas.json.xz')))))
PY
  node "$s/EXP1586/read_net.cjs" "$r" "$f" "$t/originals.json" |
    python3 -B "$t/net.py" "$s" >"$t/candidates"
fi
node "$t/native.cjs" "$r" "$s" "$f" "$t/candidates" |
  python3 -B "$d/summary.py" "$s" "$mode"
