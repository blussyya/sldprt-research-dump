set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" > "$t/roster.json"
python3 -B "$d/inject.py" "$p/EXP1795/inspect.inc" "$d/tolerances.inc" net > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$p/EXP1782/net-tail.inc" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source" "$t/roster.json" |
python3 -B "$d/report.py" net "$p/EXP1795/proof-v.json.xz" "$p/EXP1824/result.json"
