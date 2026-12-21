set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); s="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
python3 - "$s/EXP1788/check.inc" "$d/loop.inc" > "$t/check.inc" <<'PY'
import pathlib,sys
s,p=(pathlib.Path(a).read_text() for a in sys.argv[1:])
a='  picked.push({h,code:item.code'
assert s.count(a)==1
print(s.replace(a,p+'\n'+a))
PY
{ cat "$s/EXP1460/native-input.cjs"; python3 -B "$s/EXP1788/inject.py" "$t/check.inc" "$s/EXP1758/check.cjs"; } > "$t/read.cjs"
ONE=<(xz -dc "$s/EXP1658/inventory.json.xz") MANY=<(xz -dc "$s/EXP1672/inventory.json.xz") node "$t/read.cjs" "$w/reader-7fc7a2e" "$s" "$w/research" "$w/net-source" <(xz -dc "$s/EXP1448/checked.json.xz") > "$t/base.json"
cmp "$t/base.json" <(xz -dc "$s/EXP1788/proof.json.xz")
