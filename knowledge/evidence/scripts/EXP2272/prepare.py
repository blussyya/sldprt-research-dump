from pathlib import Path
import sys
import json
import lzma

s,d,t=map(Path,sys.argv[1:])
q={r['h']:r for r in json.loads((d/'cohort.json').read_bytes())}
assert sum(len(r['targets']) for r in q.values())==9
orig=json.loads((s/'EXP2265/proof.json').read_bytes())['sources']
bound={}
for r in orig:
    y=[x for x in r['positiveLocalUses'] if x[9]=='sentinel' and x[10]=='positive']
    if y:bound[r['h']]=dict(h=r['h'],config=r['config'],frame=r['frame'],targets=y)
assert q==bound

rows=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
select=[r|{'targets':[x[0] for x in q[r['h']]['targets']]} for r in rows if r['h'] in q]
assert len(select)==2 and all(r['code']==18000 and r['sel']['selected']==q[r['h']]['config'] for r in select)
(t/'roster').write_text(json.dumps(dict(rows=select)))
p=(s/'EXP2183/inject.py').read_text()
p=p.replace("h.startsWith('5f8e9db3')&&[86,155].includes(a.index)","q.targets.includes(a.index)")
a=p.index("       assert(rawPointer(a,'curve')===0);")
b=p.index('   }',a)
p=p[:a]+"       output.push(trimPrimary(h,a,o,u,N));\n"+p[b:]
(t/'inject.py').write_text(p)
raw=(s/'EXP2183/raw.inc').read_text().split('function trimEvidence',1)[0]
(t/'raw.inc').write_text(raw+(d/'primary.inc').read_text())
