"""Pin the six required streams and narrow the published archive reader."""
from pathlib import Path
import json,re,sys

s,net,out=map(Path,sys.argv[1:])
proof=json.loads((s/'EXP1910/net-proof.json').read_bytes())
rows=[(h,c,i,a,z)for h,i,c,d,a,z,*_ in proof['matches']]
assert len(rows)==7 and len({(h,i)for h,c,i,a,z in rows})==6 and {r[1] for r in rows}=={9000}
(out/'scope.json').write_text(json.dumps(dict(rows=rows),separators=(',',':')))
folder=out/'six'
folder.mkdir()
for h in {r[0] for r in rows}:
    p=net/(h+'.sldprt');assert p.is_file()
    (folder/p.name).symlink_to(p)
src=(s/'EXP1570/read_pairs.cjs').read_text()
old="const appropriate=/^(?:(?:Contents\\/)?(?:Config-\\d+-ResolvedFeatures|KeyWords(?:__ZLB)?|CMgrHdr2)|(?:_MO_VERSION_\\d+\\/)?History)$/i;"
new="const appropriate=/^(?:(?:Contents\\/)?Config-\\d+-ResolvedFeatures|(?:_MO_VERSION_\\d+\\/)?History)$/i;"
assert src.count(old)==1
src=src.replace(old,new)
q="const wanted=new Set(JSON.parse(fs.readFileSync(ATLAS)).rows.map(r=>r[0]));"
assert src.count(q)==1
src=src.replace(q,"""const scope=new Map();
for(const [h,c,i]of JSON.parse(fs.readFileSync(ATLAS)).rows){const ids=scope.get(h)??new Set();ids.add(i);scope.set(h,ids);}
const wanted=new Set(scope.keys());""")
q=" const rows=saved.map(x=>[all.indexOf(x),x.name,(x===mgr?b:read(x)).toString('base64')]);"
assert src.count(q)==1
src=src.replace(" const b=read(mgr);\n","")
src=src.replace(q," const rows=saved.filter(x=>scope.get(h).has(all.indexOf(x))&&/ResolvedFeatures$/i.test(x.name)).map(x=>[all.indexOf(x),x.name,read(x).toString('base64')]);")
(out/'read.cjs').write_text(src)
