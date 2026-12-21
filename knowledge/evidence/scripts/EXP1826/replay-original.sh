set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"; t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/inject.py" "$p/EXP1788/check.inc" "$d/tolerances.inc" original > "$t/inspect"
{ cat "$p/EXP1460/native-input.cjs"; python3 -B "$p/EXP1788/inject.py" "$t/inspect" "$p/EXP1758/check.cjs"; } > "$t/check.cjs"
ONE=<(xz -dc "$p/EXP1658/inventory.json.xz") MANY=<(xz -dc "$p/EXP1672/inventory.json.xz") \
node "$t/check.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$w/net-source" <(xz -dc "$p/EXP1448/checked.json.xz") |
python3 -B "$d/report.py" original "$p/EXP1788/proof.json.xz"
