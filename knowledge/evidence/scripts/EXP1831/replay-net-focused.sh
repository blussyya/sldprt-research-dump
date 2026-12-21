set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$p/EXP1448/checked.json.xz" | python3 -c 'import json,sys; x=json.load(sys.stdin); d={r[0] for r in json.load(open(sys.argv[1]))}; x["rows"]=[r for r in x["rows"] if r["h"] in d]; print(json.dumps(x))' "$p/EXP1809/net.json" > "$t/roster"
python3 -B "$p/EXP1809/inject.py" "$p/EXP1776/inspect.inc" > "$t/base"
python3 -B "$d/extend.py" "$t/base" "$d/ruling.inc" > "$t/inspect"
python3 -B "$p/EXP1776/net-tail.py" "$p/EXP1759/net-tail.inc" > "$t/tail"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1744/read-net.cjs" "$t/inspect" net "$t/tail" > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/net-source" "$t/roster" | python3 -c 'import json,lzma,sys; a=json.load(sys.stdin); b=json.loads(lzma.open(sys.argv[1]).read().splitlines()[1]); out=[]; assert len(a)==len(b)
for x,y in zip(a,b):
 c=x.pop("codes"); assert x==y and len(c)==len(y["associations"])
 out.append([x["h"],x["stream"],x["frame"],x["expandedDigest"],c])
assert sum(len(x[-1]) for x in out)==3
print(json.dumps(out,separators=(",",":")))' "$p/EXP1776/proof.ndjson.xz"
