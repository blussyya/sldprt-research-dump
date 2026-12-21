"""Join the 2101 residual cohort and the two additional 2079 source tracks."""
from pathlib import Path
from hashlib import sha256
import json,lzma,sys

p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='e38769324ab9a090b1c6d9c1d26135f91c3dfdff64d7a609412301b810e4fa2a'
source=json.loads(lzma.decompress(Path(sys.argv[2]).read_bytes()))
prior={(r['h'],r['stream'],r['frame'],r['curve']):r for r in source}
out=[]
matched=set()
for f in json.loads(p):
    picked=[r for r in f.get('remaining',[]) if r.get('uv')==4 and r.get('family')==['B_SURFACE','CYLINDER']]
    if not picked:continue
    k={x:f[x]for x in ('h','code','config','stream','frame','streamDigest','expandedDigest')}
    curves=[]
    for c in sorted({r['curve']for r in picked}):
        rr=[r for r in picked if r['curve']==c];v=rr[0]
        s=prior.get((f['h'],f['stream'],f['frame'],c))
        if s:
            assert s['source']==f['expandedDigest'] and s['streamHash']==f['streamDigest']
            assert s['chart']==v['chart'] and s['data']==v['companion'] and len(s['rows'])==v['chartRows']
            assert [x[1]for x in s['support']]==v['family']
            matched.add(c)
        curves.append(dict(curve=c,chart=v['chart'],companion=v['companion'],family=v['family'],
                           chartRows=v['chartRows'],fieldStart=v['fieldStart'],
                           residual=[[r['begin'],r['end']]for r in rr]))
    other=[s for s in source if s['h']==f['h'] and s['stream']==f['stream'] and s['frame']==f['frame']
           and s['curve'] not in {r['curve']for r in picked}]
    for s in other:
        assert s['source']==f['expandedDigest'] and s['streamHash']==f['streamDigest']
        assert [x[1]for x in s['support']]==['CYLINDER','B_SURFACE']
        curves.append(dict(curve=s['curve'],chart=s['chart'],companion=s['data'],family=[x[1]for x in s['support']],
                           chartRows=len(s['rows']),fieldStart=None,residual=[]))
    out.append(dict(**k,rows=sorted(curves,key=lambda r:r['curve'])))
assert len(out)==2 and matched=={184,191}
assert sum(len(r['rows'])for r in out)==6
assert sum(q['chartRows']for r in out for q in r['rows'])==2203
assert sum(z-a for r in out for q in r['rows']for a,z in q['residual'])==31328
print(json.dumps(out,sort_keys=True,separators=(',',':')))
