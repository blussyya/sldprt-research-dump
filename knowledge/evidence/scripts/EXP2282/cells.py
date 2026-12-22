from pathlib import Path
import sys

oldD=Path(sys.argv[1]).resolve()
src=oldD/'plane.py'
sys.argv=[str(src),str(oldD/'proof.json')]
exec(compile(src.read_text().split('counts=Counter()',1)[0],str(src),'exec'))
R=json.loads((oldD/'plane-final.json').read_text())
go={tuple(r[:4])+(r[4],):r for r in R['rows']
    if not (r[7] or r[8] or r[9]=='outsideXYZCell' or any(x[1]=='strictXYZCell' for x in r[-2]))}
assert len(go)==4
result=[]
for f in json.load(sys.stdin):
    key=tuple(f[k] for k in ('h','stream','frame'))
    for r in f.get('rows',[]):
        k=(*key,r['curve'])
        if k not in ref:
            continue
        assert r['nurbs']==ref.pop(k)
        Q={q[-1]:t for q,t in go.items() if q[:-1]==k}
        if not Q:
            continue
        P=words(r['controls'])
        A=tuple(tuple(tuple(P[p+j:p+j+4]) for j in range(0,12,4)) for p in range(0,len(P),12))
        assert len(P)==48 and all(p[-1]>0 for a in A for p in a)
        O,N=map(words,r['plane'])
        data=get(r['data']); xyz=get(r['xyz']); D=domain(r['axes'],'common')
        for n,v in sorted(Q.items()):
            go.pop((*k,n))
            a=32*n+16
            assert v[5]==a+r['data'][0]
            uv=bins(data[a:a+16])
            xy=bins(xyz[24*n:24*n+24])
            assert uv and xy
            p0,norm=uv[0],normalized(D,uv[1])
            assert norm is not None and all(a<b for a,b in norm)
            assert not xyz_box_misses(xy[1],O,N)
            counts=Counter()
            def explore(rect,depth,path):
                counts['boxes']+=1
                B=contract(A,*rect)
                C=tuple(p for v in B for p in v)
                if strict_sign([plane_coeff(p,O,N) for p in C]):
                    counts['excluded:plane']+=1;return None
                state=xyz_status(C,xy[1])
                if state=='outsideXYZCell':
                    counts['excluded:XYZ']+=1;return None
                nt=tuple((a+b)/2 for a,b in rect)
                result=[axis_root(A,rect,nt,xy[1],O,N,j) for j in (0,1)]
                if any(y=='strictXYZCell' for x,y in result):
                    return [path,result]
                if depth>=12:
                    counts['unresolved']+=1;return None
                j=depth%2
                p,q=rect[j];m=(p+q)/2
                for side,w in enumerate(((p,m),(m,q))):
                    new=list(rect);new[j]=w
                    hit=explore(tuple(new),depth+1,[*path,side])
                    if hit:
                        return hit
                return None
            hit=explore(norm,0,[])
            result.append([*k,n,v[5],counts,hit])
assert not ref and not go and len(result)==4
print(json.dumps(sorted(result),sort_keys=True,separators=(',',':')))
