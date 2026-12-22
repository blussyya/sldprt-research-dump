from pathlib import Path
import sys
import json
import lzma

s,d,t=map(Path,sys.argv[1:])
a=json.loads((d/'cohort.json').read_bytes());q={a['h']:a}
assert sum(len(r['targets']) for r in q.values())==1
rows=json.load(lzma.open(s/'EXP1448/checked.json.xz'))['rows']
select=[r|{'targets':[x[0] for x in q[r['h']]['targets']]} for r in rows if r['h'] in q]
assert len(select)==1 and all(r['code']==16000 and r['sel']['selected']==q[r['h']]['config'] for r in select)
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
raw=raw.replace('vertexWords:[precision(w),precision(v)]','vertexWords:[precision(w),precision(v)],faceWord:precision(F),finSense:f.values.sense,trimSense:t.values.sense,spSense:sp.values.sense')
(t/'raw.inc').write_text(raw)
