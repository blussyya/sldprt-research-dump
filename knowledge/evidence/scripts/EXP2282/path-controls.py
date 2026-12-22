from pathlib import Path
import sys

d=Path(sys.argv[1]).resolve()
root=Path(sys.argv[2])
src=d/'plane.py'
sys.argv=[str(src),str(d/'proof.json')]
exec(compile(src.read_text().split('counts=Counter()',1)[0],str(src),'exec'))
P=json.loads(root.read_text())
want={tuple(v[:4]):v for v in P if v[-1]}
output=[]
for f in json.load(sys.stdin):
    key=tuple(f[k] for k in ('h','stream','frame'))
    bas={}; cases={}
    for r in f.get('rows',[]):
        k=(*key,r['curve'])
        if k not in ref:
            continue
        assert r['nurbs']==ref.pop(k)
        V=words(r['controls']); assert len(V)==48
        A=tuple(tuple(V[i+j:i+j+4] for j in range(0,12,4)) for i in range(0,len(V),12))
        D=domain(r['axes'],'common')
        assert bas.setdefault(r['nurbs'],(A,D))==(A,D)
        if k in want:cases[k]=r
    for k,r in sorted(cases.items()):
        row=want.pop(k); n,p,_,(branches,_) = row[4:]
        b=get(r['data']);X=get(r['xyz'])
        a=32*n+16; assert r['data'][0]+a==p
        v=bins(b[a:a+16]); x=bins(X[24*n:24*n+24]); assert v and x
        O,N=map(words,r['plane'])
        orig=bas[r['nurbs']]
        def match(uv,xyz,base):
            if uv is None or xyz is None:return False
            A,D=base; q=normalized(D,uv[1])
            if q is None or xyz_box_misses(xyz[1],O,N):return False
            rect=list(q)
            for depth,s in enumerate(branches):
                j=depth%2; l,h=rect[j]; m=(l+h)/2
                rect[j]=(l,m) if s==0 else (m,h)
            nt=tuple((l+h)/2 for l,h in rect)
            test=[axis_root(A,rect,nt,xyz[1],O,N,j) for j in (0,1)]
            return any(y=='strictXYZCell' for t,y in test)
        assert match(v,x,orig)
        other=match(bins(b[a-16:a]),x,orig)
        swap=match((v[0][::-1],v[1][::-1]),x,orig)
        shifts=[match(bins(b[a+s:a+s+16]),x,orig) for s in (-8,-4,-2,2,4,8)]
        peers=[match(v,bins(X[24*j:24*j+24]),orig) for j in (n-1,n+1) if 0<=j<r['count']]
        otherNurbs=[(i,match(v,x,basis)) for i,basis in sorted(bas.items()) if i!=r['nurbs']]
        output.append([*k,n,p,other,swap,shifts,peers,otherNurbs])
assert not want and not ref
print(json.dumps(sorted(output),sort_keys=True,separators=(',',':')))
