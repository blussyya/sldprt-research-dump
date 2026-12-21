set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); w=$(realpath "$1"); p="$w/research/knowledge/evidence/scripts"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
xz -dc "$p/EXP1670/scope.json.xz" > "$t/scope"
xz -dc "$p/EXP1688/proof.json.xz" > "$t/frames"
python3 -B "$p/EXP1809/inject.py" "$p/EXP1776/inspect.inc" > "$t/base"
python3 -B "$d/extend.py" "$t/base" "$d/ruling.inc" > "$t/inspect"
python3 -B "$p/EXP1753/inject.py" "$p/EXP1730/read.cjs" "$t/inspect" original > "$t/read.cjs"
node "$t/read.cjs" "$w/reader-7fc7a2e" "$p" "$w/research" "$t/scope" "$t/frames" |
python3 -c 'import json,lzma,sys; a=json.load(sys.stdin); b=json.loads(lzma.open(sys.argv[1]).readline()); out=[]; assert len(a)==len(b); 
for x,y in zip(a,b):
 c=x.pop("codes"); assert x==y; assert len(c)==len(y["associations"]);
 if c: out.append([x["h"],x["stream"],x["frame"],x["expandedDigest"],c])
print(json.dumps(out,separators=(",",":")))' "$p/EXP1776/proof.ndjson.xz"
