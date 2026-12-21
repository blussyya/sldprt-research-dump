#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"; r="$w/reader-7fc7a2e"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
printf '%s\n' '{"rows":[]}' > "$t/empty.json"
xz -dc "$s/EXP186/atlas.json.xz" | python -c 'import json,sys; print(json.dumps(dict(rows=[[h] for h in sorted(json.load(sys.stdin))])))' > "$t/originals.json"
node "$d/read.cjs" "$r" "$w/research" "$d/scope.json" | python "$d/check.py" "$s" original "$d/scope.json" | cmp - "$d/proof.json"
node "$d/read.cjs" "$r" "$w/net-source/parts" "$t/originals.json" net | python "$d/check.py" "$s" net "$t/empty.json" | cmp - <(xz -dc "$d/net.json.xz")
