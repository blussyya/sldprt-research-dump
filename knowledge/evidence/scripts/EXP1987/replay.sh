#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); r=$(realpath "$1"); s=$(realpath "$2"); fixtures=$(realpath "$3")
t=$(mktemp -d);trap 'rm -rf -- "$t"' EXIT
python3 -B "$s/EXP1983/scout.py" "$s" "$fixtures" > "$t/witness.json"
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
python3 -B - "$s/EXP1983/proof.json" "$t/registry.json" <<'PY'
from pathlib import Path
import json,sys
old=json.loads(Path(sys.argv[1]).read_bytes())["strictRegistry"]
new=json.loads(Path(sys.argv[2]).read_bytes())
assert len(old)==len(new)==6
for a,b in zip(old,new,strict=True):
    assert (a["h"],a["i"],a["code"])==(b["h"],b["i"],b["code"])
    keys=("reached","stop","classes","objects","complete")
    assert tuple(a[k]for k in keys)==tuple(b["strict"][k]for k in keys)
    assert [r[:6]for r in b["strict"]["candidates"]]==a["rows"]
    ref=b["referenceAware"]
    assert not any(r[-1]for r in b["strict"]["candidates"]+ref["candidates"])
    if b["h"][:8] in {"f1c0c009","f2a1ed2a"}:
        assert ref["refs"]==[[1872,74,"preloaded"]]
        assert (ref["reached"],ref["complete"],ref["classes"],ref["objects"],ref["stop"])==(5060,15,17,40,"unknown class index 32512")
        assert all(ref["reached"]<r[2]for r in ref["candidates"])
    else:
        assert b["strict"]==ref
print(json.dumps(new,sort_keys=True,separators=(",",":")))
PY
