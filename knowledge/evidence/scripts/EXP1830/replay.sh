set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; prior="$p/EXP1816"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
h=5f8e9db311f3640d5101d475ed4e082e2c4d11c5befb44649970385c92958203
xz -dc "$p/EXP1670/scope.json.xz" | python3 -c 'import sys,json; print(json.dumps([r for r in json.load(sys.stdin) if r["h"]==sys.argv[1] and r["stream"]==0 and r["frame"]==0]))' "$h" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" | python3 -c 'import sys,json; v=json.load(sys.stdin); v["frames"]=[r for r in v["frames"] if r["h"]==sys.argv[1] and r["stream"]==0 and r["frame"]==0]; print(json.dumps(v))' "$h" > "$t/frames"
python3 -B "$prior/inject.py" "$p/EXP1776/inspect.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
sed -i "s/counts.verifiedFrames===289/counts.verifiedFrames===1/" "$t/read.cjs"
python3 -B "$p/EXP1822/extend.py" "$prior/check.py" "$p/EXP1822/audit.inc" > "$t/check.py"
python3 -B "$d/extend.py" "$t/check.py" "$d/rounding.inc" > "$t/round.py"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" | PYTHONPATH="$prior" python3 -B "$t/round.py" "$p/EXP1776/proof.ndjson.xz" > "$t/result"
head -1 "$t/result" | cmp - "$prior/proof.json"
sed -n '2p' "$t/result" | cmp - "$p/EXP1822/proof.json"
sed -n '3p' "$t/result"
