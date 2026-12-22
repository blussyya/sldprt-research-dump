from pathlib import Path
import sys

S=Path(sys.argv[1])
D=S/'EXP2278'
p=D/'plane.py'
sys.argv=[str(p),str(D/'proof.json')]
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'))
P=json.loads((D/'plane-final.json').read_bytes())
past={tuple(r[:5]):r for r in P['rows']}
assert len(past)==447 and P['counts']['boxOutside']==64

def clipped(A,B):
    M=[]
    for (a,b),(_, (x,y)) in zip(A,B,strict=True):
        lo,hi=max(a,x),min(b,y)
        if lo>hi:return None
        M.append((lo,hi))
    return tuple(M)

def delta_class(a,c):
    r,s=c
    x,y=a
    if y<r:return 'strictly below',r-y
    if x>s:return 'strictly above',x-s
    if x>=r and y<=s:return 'contained',F(0)
    if min(y,s)==max(x,r):return 'boundary touch',F(0)
    return 'partly inside',F(0)

def exponent(u):
    if not u:return None
    t=u.numerator.bit_length()-u.denominator.bit_length()
    t-=F(2)**t>u
    assert F(2)**t<=u<F(2)**(t+1)
    return t

counts=Counter();rows=[]
for f in json.load(sys.stdin):
    prefix=tuple(f[k] for k in ('h','stream','frame'))
    for r in f.get('rows',[]):
        k=(*prefix,r['curve'])
        if k not in ref:continue
        assert ref.pop(k)==r['nurbs'] and r['rat'] and r['dim']==4
        O,N=map(words,r['plane'])
        controls=words(r['controls'])
        assert len(controls)==48
        A=tuple(tuple(tuple(controls[o+i:o+i+4]) for i in range(0,12,4)) for o in range(0,48,12))
        assert all(p[-1]>0 for a in A for p in a)
        cand={m:domain(r['axes'],m) for m in ('common','extended')}
        cand['canonical']=[(knots,knots) for knots,_ in cand['common']]
        X,H=map(get,(r['xyz'],r['data']))
        for i in range(r['count']):
            b=i*32+16
            v=bins(H[b:b+16]); xyz=bins(X[i*24:i*24+24])
            assert v and xyz
            key=(*k,i)
            if key in past:
                assert any(normalized(cand[m],v[1]) for m in ('common','extended'))
                continue
            assert not any(normalized(cand[m],v[1]) for m in ('common','extended'))
            counts['rows']+=1
            R={}
            for m,D1 in cand.items():
                cats=[delta_class(a,z) for a,(_,z) in zip(v[1],D1,strict=True)]
                cut=clipped(v[1],D1)
                row=dict(axes=[[q,exponent(g)] for q,g in cats],empty=cut is None)
                R[m]=row
                counts[m+':nonempty']+=cut is not None
                if cut is None:continue
                rc=normalized(D1,cut)
                net=contract(A,*rc)
                P1=tuple(p for a in net for p in a)
                plane=strict_sign([plane_coeff(p,O,N) for p in P1])
                bad=xyz_box_misses(xyz[1],O,N)
                pos=xyz_status(P1,xyz[1])
                root=[axis_root(A,rc,tuple((a+b)/2 for a,b in rc),xyz[1],O,N,j) for j in (0,1)] if not plane and not bad else []
                row.update(plane=plane,xyzPlaneExcluded=bad,chartXYZ=pos,centerRoot=root)
                counts[m+':excluded']+=bool(plane or bad or pos=='outsideXYZCell')
                counts[m+':witness']+=any(q[1]=='strictXYZCell' for q in root)
            rows.append([*key,r['data'][0]+b,R])
assert not ref and len(rows)==64
print(json.dumps(dict(counts=counts,rows=sorted(rows)),sort_keys=True,separators=(',',':')))
