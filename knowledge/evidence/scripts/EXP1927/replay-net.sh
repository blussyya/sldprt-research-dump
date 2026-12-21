set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf -- "$t"' EXIT
xz -dc "$p/EXP1806/net.json.xz" > "$t/prior"
xz -dc "$p/EXP1448/checked.json.xz" | python3 -c 'import json,sys; p={r[0] for r in json.load(open(sys.argv[1]))["rows"]}; assert len(p)==15; x=json.load(sys.stdin); x["rows"]=[r for r in x["rows"] if r["group"]=="net" and r["h"] in p]; assert len(x["rows"])==len(p); print(json.dumps(x))' "$t/prior" >"$t/roster"
node "$p/EXP1744/read-net.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source/parts" "$t/roster" |
python3 -B "$p/EXP1890/net.py" "$d/check.py" "$p/EXP1715/certify.py" "$t/prior"
