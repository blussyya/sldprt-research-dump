from pathlib import Path
import sys

d=Path(__file__).resolve().parent
src=d/'plane.py'
prefix=src.read_text().split('counts=Counter()',1)[0]
scope=sys.argv[1:3]
sys.argv=[str(src),scope[0]]
exec(compile(prefix,str(src),'exec'))
P=json.load(open(scope[1]))
want={tuple(v[:4]):v for v in P['positives']}
result=[]
for f in json.load(sys.stdin):
    key=tuple(f[k] for k in ('h','stream','frame'))
    unique={}
    sources={}
    for r in f.get('rows',[]):
        z=(*key,r['curve'])
        if z not in ref:
            continue
        assert ref.pop(z)==r['nurbs']
        v=words(r['controls'])
        A=tuple(tuple(tuple(v[p+j:p+j+4]) for j in range(0,12,4)) for p in range(0,len(v),12))
        D=domain(r['axes'],'common')
        assert len(v)==48 and all(p[-1]>0 for a in A for p in a)
        val=(A,D)
        assert unique.setdefault(r['nurbs'],val)==val
        if z in want:
            sources[z]=r
    for k,r in sorted(sources.items()):
        p=want.pop(k)
        n,at=p[4:6]; data=get(r['data']); rawx=get(r['xyz'])
        assert at==r['data'][0]+32*n+16
        rawuv=data[n*32+16:n*32+32]
        uv=bins(rawuv); px= bins(rawx[n*24:n*24+24])
        assert uv is not None and px is not None
        O,N=map(words,r['plane'])
        used=r['nurbs']; original=unique[used]
        assert candidate(uv,original[1],px[1],original[0],O,N)
        alts=[[j,A==original[0],candidate(uv,D,px[1],A,O,N)] for j,(A,D) in sorted(unique.items()) if j!=used]
        result.append([*k,n,at,used,alts])
assert not want and not ref
print(json.dumps(result,sort_keys=True,separators=(',',':')))
