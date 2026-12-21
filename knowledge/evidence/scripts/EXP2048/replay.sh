#!/usr/bin/env bash
set -euo pipefail
d=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
w=$(realpath "$1");s="$w/research/knowledge/evidence/scripts";r="$w/reader-7fc7a2e"
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python -B "$d/scope.py" "$s" > "$t/scope"
node "$d/replay-archive.cjs" "$r" "$s" "$w/research" "$w/net-source/parts" "$t/scope" > "$t/census"
cmp "$t/census" <(xz -dc "$d/census.json.xz")
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
python -B "$d/topology-input.py" "$s" "$t/census" > "$t/top-scope"
python -B "$d/inject-topology.py" "$s/EXP1843/read.cjs" > "$t/top.cjs"
node "$t/top.cjs" "$r" "$s" "$w/research" "$t/top-scope" "$t/frames" > "$t/topology"
cmp "$t/topology" "$d/topology.json"
python - "$t/scope" <<'PY' > "$t/features-scope"
import json,sys
p=json.load(open(sys.argv[1])); p['rows']=[r for r in p['rows']if r['h'][:8] in ('bf11f45c','d889c6fc','4df87793','be0e76cf','2693f32a')]
assert len(p['rows'])==5
print(json.dumps(p))
PY
node "$s/EXP1619/read_features_selector.cjs" "$r" "$w/research" "$t/features-scope" original |
  python -B "$s/EXP1619/check_features_selector.py" "$t/features-scope" > "$t/features"
cmp "$t/features" "$d/features.json"
python -B "$d/report.py" "$s" "$t/census" "$t/topology" "$t/features" | cmp - "$d/summary.json"
