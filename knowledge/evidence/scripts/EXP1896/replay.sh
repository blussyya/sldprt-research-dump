set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
h=3c4752f1edd6c3ab1f0ae159723c3287a19c241076b9c48b722b0ff1d870954c
xz -dc "$p/EXP1670/scope.json.xz" | python3 -c 'import sys,json; print(json.dumps([r for r in json.load(sys.stdin) if r["h"]==sys.argv[1] and r["stream"]==0 and r["frame"]==0]))' "$h" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" | python3 -c 'import sys,json; v=json.load(sys.stdin); v["frames"]=[r for r in v["frames"] if r["h"]==sys.argv[1] and r["stream"]==0 and r["frame"]==0]; print(json.dumps(v))' "$h" > "$t/frames"
python3 -B "$d/inject.py" "$p/EXP1730/read.cjs" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
python3 -B "$d/check.py" "$p/EXP1689/proof.json.xz" "$p/EXP1741/proof.json.xz" "$d/../EXP1867/proof.json" "$p/EXP1715/certify.py"
