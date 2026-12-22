from pathlib import Path
import sys
import json
import lzma

s,d,t=map(Path,sys.argv[1:])
q={r['h']:r for r in json.loads((d/'cohort.json').read_bytes())}
assert sum(len(r['targets']) for r in q.values())==9
eligible={(j['h'],j['edge']) for j in json.loads((s/'EXP2268/proof.json').read_bytes())['sources'] if j['rawEvaluatorRefusal']}
upstream={r['h']:r for r in json.loads((s/'EXP2266/cohort.json').read_bytes())}
for h,r in q.items():
    a=upstream[h]
    assert r==a|dict(targets=[x for x in a['targets'] if (h,x[0]) in eligible])
assert {(h,x[0]) for h,r in q.items() for x in r['targets']}==eligible

rows=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
select=[r|{'targets':[x[0] for x in q[r['h']]['targets']]} for r in rows if r['h'] in q]
assert len(select)==1 and all(r['code']==18000 and r['sel']['selected']==q[r['h']]['config'] for r in select)
(t/'roster').write_text(json.dumps(dict(rows=select)))
p=(s/'EXP2183/inject.py').read_text()
p=p.replace("h.startsWith('5f8e9db3')&&[86,155].includes(a.index)","q.targets.includes(a.index)")
(t/'inject.py').write_text(p)
raw=(s/'EXP2183/raw.inc').read_text()
raw=raw.replace("plane:['pvec','normal','x_axis'].map(x=>rr(host,x,'v')),p:", """plane:host.name==='PLANE'?['pvec','normal','x_axis'].map(x=>rr(host,x,'v')):null,
  radius:host.name==='CYLINDER'?rr(host,'radius','f'):null, cylinder:host.name==='CYLINDER'?['pvec','axis','x_axis'].map(x=>rr(host,x,'v')):null,p:""")
(t/'raw.inc').write_text(raw)
raw=raw.replace("points:[B.index,A.index],","points:[B.index,A.index],vertices:[w.index,v.index],")
(t/'raw.inc').write_text(raw)
