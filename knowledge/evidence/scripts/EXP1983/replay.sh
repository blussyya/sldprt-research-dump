#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); s=$(realpath "$2"); fixtures=$(realpath "$3")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B "$d/scout.py" "$s" "$fixtures" > "$t/witness.json"
python3 - "$t/witness.json" "$s/EXP1570/read_pairs.cjs" "$t/read-rf.cjs" "$t/targets.json" <<'PY'
from pathlib import Path
import json,sys
a,read,out,index=map(Path,sys.argv[1:])
q=read.read_text()
anchor="const wanted=new Set(JSON.parse(fs.readFileSync(ATLAS)).rows.map(r=>r[0]));"
change="""const wanted=new Map();
for(const [h,i]of JSON.parse(fs.readFileSync(ATLAS)).rows){
  if(!wanted.has(h))wanted.set(h,new Set());
  wanted.get(h).add(i);
}"""
assert q.count(anchor)==1
old="const saved=all.filter(x=>appropriate.test(x.name));"
new=r"const saved=all.filter((x,i)=>appropriate.test(x.name)&&(/(?:^|\/)History$/.test(x.name)||wanted.get(h).has(i)&&x.name.endsWith('-ResolvedFeatures')));"
assert q.count(old)==1
out.write_text(q.replace(anchor,change).replace(old,new))
index.write_text(json.dumps(dict(rows=sorted(set((r["h"],r["i"])for r in json.loads(a.read_bytes())))),separators=(",",":")))
PY
node "$t/read-rf.cjs" "$r" "$fixtures" "$t/targets.json" > "$t/streams.ndjson"
node "$d/registry.cjs" "$s" "$t/streams.ndjson" "$t/witness.json" > "$t/registry.json"
python3 - "$t/witness.json" "$t/registry.json" <<'PY'
import json,sys
w,r=(json.load(open(f))for f in sys.argv[1:])
assert len(w)==11 and len(r)==6 and sum(len(q["rows"])for q in r)==11
print(json.dumps(dict(witnesses=w,strictRegistry=r),sort_keys=True,separators=(",",":")))
PY
