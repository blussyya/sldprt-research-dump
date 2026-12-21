set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); s=$(realpath "$2"); t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
sed '0,/function inspect(/s//function priorInspect(/' "$s/EXP1805/inspect.inc" > "$t/base"
cat "$t/base" "$d/extension.inc" > "$t/add"
xz -dc "$s/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$s/EXP1688/proof.json.xz" > "$t/frames"
xz -dc "$s/EXP1448/checked.json.xz" > "$t/roster"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1730/read.cjs" "$t/add" original > "$t/orig.js"
python3 -B "$s/EXP1753/inject.py" "$s/EXP1744/read-net.cjs" "$t/add" net "$s/EXP1782/net-tail.inc" > "$t/net.js"
node "$t/orig.js" "$1" "$s" "$3" "$t/scope" "$t/frames" > "$t/orig.json" &
a=$!
if [ "${ORIG_ONLY:-0}" = 1 ]; then wait "$a"; printf "[]
" > "$t/net.json"; python3 "$d/report.py" "$t/orig.json" "$t/net.json"; exit; fi
node "$t/net.js" "$1" "$s" "$4" "$t/roster" > "$t/net.json" 2> "$t/net-census" &
b=$!
wait "$a"; if ! wait "$b"; then cat "$t/net-census" >&2; exit 1; fi
python3 "$d/report.py" "$t/orig.json" "$t/net.json"
