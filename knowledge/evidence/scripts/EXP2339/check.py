from pathlib import Path
import sys
S=Path(sys.argv[1])
OLD=Path(sys.argv[2])
p=OLD/'check.py'
t=p.read_text()
sys.argv=[str(p),str(S)]
exec(compile(t.split('\ncounts=Counter()',1)[0],str(p),'exec'))

original_restrict=restrict
def affine_restrict(P,a,b):
    d=len(P)-1
    out=[]
    for i in range(d+1):
        q=tuple(P)
        for t in (a,)*(d-i)+(b,)*i:
            q=tuple(mix(x,y,t) for x,y in zip(q,q[1:]))
        out.append(q[0])
    return tuple(out)

old=json.loads((OLD/'proof.json').read_bytes())
todo={tuple(r[:5]):r for r in old['rows']}
assert len(todo)==64
restrict=affine_restrict

def inspect(A,D,xyz,O,N):
    proof={}
    B=contract(A,*D)
    P=tuple(v for row in B for v in row)
    proof['positiveWeights']=all(p[-1]>0 for p in P)
    if not proof['positiveWeights']:
        return proof
    sg=strict_sign([plane_coeff(p,O,N) for p in P])
    pos=xyz_status(P,xyz)
    raw=xyz_box_misses(xyz,O,N)
    proof.update(planeSign=sg,xyzBoxState=pos,xyzPlaneExcluded=raw)
    if sg or raw or pos=='outsideXYZCell':
        return dict(proof,result='excluded')
    center=tuple((a+b)/2 for a,b in D)
    roots=[axis_root(A,D,center,xyz,O,N,j) for j in (0,1)]
    return dict(proof,result=('root in all cells' if any(v=='strictXYZCell' for _,v in roots) else 'not excluded'),fixedAxisCenterRoots=roots)

def linear_v(A,edge):
    result=[]
    for a,b,c in A:
        assert edge in (0,1)
        if edge==0:
            result.append((a,b,tuple(2*y-x for x,y in zip(a,b))))
        else:
            result.append((tuple(2*x-y for x,y in zip(b,c)),b,c))
    return tuple(result)

def around(A,rect,xyz,O,N,depth,path,visited):
    R=inspect(A,rect,xyz,O,N)
    visited[R.get('result','weight refusal')]+=1
    if R.get('result')=='root in all cells':return path
    if R.get('result')=='excluded':return None
    if depth>=12:
        visited['unresolvedLeaves']+=1
        return None
    j=depth%2; lo,hi=rect[j]; mid=(lo+hi)/2
    for bit,iv in enumerate(((lo,mid),(mid,hi))):
        child=list(rect); child[j]=iv
        w=around(A,tuple(child),xyz,O,N,depth+1,path+[bit],visited)
        if w is not None:return w
    return None

counts=Counter()
rows=[]
for f in json.load(sys.stdin):
    pref=tuple(f[k] for k in ('h','stream','frame'))
    for r in f.get('rows',[]):
        k=(*pref,r['curve'])
        if k not in ref:continue
        assert ref.pop(k)==r['nurbs'] and r['rat'] and r['dim']==4
        ids=[i for i in range(r['count']) if (*k,i) in todo]
        if not ids:continue
        v=words(r['controls'])
        A=tuple(tuple(tuple(v[o+i:o+i+4]) for i in range(0,12,4)) for o in range(0,48,12))
        assert all(p[-1]>0 for row in A for p in row)
        guards=((F(1,8),F(7,8)),(F(1,3),F(2,3)))
        control=contract(A,*guards)
        restrict=original_restrict
        assert control==contract(A,*guards)
        restrict=affine_restrict
        O,N=map(words,r['plane'])
        X,H=map(get,(r['xyz'],r['data']))
        charts=domain(r['axes'],'common')
        for i in ids:
            row=todo.pop((*k,i))
            a=i*32+16
            assert r['data'][0]+a==row[5]
            q=bins(H[a:a+16]); xy=bins(X[24*i:24*i+24])
            assert q and xy and row[-1]['canonical']['empty']
            uv=tuple(((p-l)/(h-l),(q-l)/(h-l)) for ((l,h),_),(p,q) in zip(charts,q[1],strict=True))
            assert 0<=uv[0][0]<=uv[0][1]<=1 and (uv[1][1]<0 or uv[1][0]>1)
            o=F(0) if uv[1][1]<0 else F(1)
            call=inspect(A,uv,xy[1],O,N)
            clamp=inspect(A,(uv[0],(o,o)),xy[1],O,N)
            line=inspect(linear_v(A,o),uv,xy[1],O,N)
            diag={}
            for label,result in [('continuation',call),('canonical-boundary',clamp),('linear-continuation',line)]:
                counts[(label,result.get('result','weight refusal'))]+=1
            center=tuple((a+b)/2 for a,b in uv)
            alpha=contract(A,*[(a,a) for a in center])[0][0]
            assert alpha[-1]>0
            diag['literalSavedUV']={'onPlane':plane_coeff(alpha,O,N)==0,
                                    'matchesXYZ':tuple(x/alpha[-1] for x in alpha[:3])==xy[0]}
            for label,result,patch in [('continuation',call,A),('linear-continuation',line,linear_v(A,o))]:
                if result.get('result')!='not excluded':continue
                seen=Counter()
                path=around(patch,uv,xy[1],O,N,0,[],seen)
                diag[label+'Subdivision']=dict(path=path,counts=seen,
                            entirelyExcluded=path is None and not seen['unresolvedLeaves'])
                counts[(label,'excluded by subdivision')]+=diag[label+'Subdivision']['entirelyExcluded']
            if call.get('result')=='root in all cells':
                ctl=Counter()
                for j in (i-1,i+1):
                    if 0<=j<r['count']:
                        q0=bins(X[24*j:24*j+24])
                        assert q0
                        ctl['neighborXYZ checks']+=1
                        ctl['neighborXYZ accepts']+=inspect(A,uv,q0[1],O,N).get('result')=='root in all cells'
                for dx in (-8,-4,-2,2,4,8):
                    if 0<=a+dx<=len(H)-16:
                        ctl['shifted reads']+=1
                        u2=bins(H[a+dx:a+dx+16])
                        if u2 is None:continue
                        w=tuple(((p-l)/(h-l),(q-l)/(h-l)) for ((l,h),_),(p,q) in zip(charts,u2[1],strict=True))
                        if not (0<=w[0][0]<=w[0][1]<=1 and (w[1][1]<0 or w[1][0]>1)):continue
                        ctl['shifted same-domain candidates']+=1
                        ctl['shifted accepts']+=inspect(A,w,xy[1],O,N).get('result')=='root in all cells'
                ctl['own L limit echoes']=sum(t=='L' and get(p)==X[24*i:24*i+24] for _,t,p in r['limits'])
                diag['controls']=ctl
            rows.append([*k,i,row[5],call,clamp,line,diag])
assert not todo and not ref and len(rows)==64
print(json.dumps(dict(rows=sorted(rows),counts=[[*k,v] for k,v in sorted(counts.items())]),sort_keys=True,separators=(',',':')))
