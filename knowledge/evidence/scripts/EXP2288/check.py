from pathlib import Path
import sys,struct
from collections import Counter
S=Path(sys.argv[1])
p=S/'EXP2106/check.py'
src=p.read_text()
exec(compile(src[:src.index('# Fixed synthetic plane')],str(p),'exec'))
P=json.loads((S/'EXP2106/final.json').read_text())
identity=lambda r:(r['h'],r['stream'],r['frame'],r['curve'])
reference={identity(r):r for r in P['rows']}
assert P['distinctStrictJointXYZ']==8 and len(reference)==42

def signedcell(x):
    a,b=cell(x)
    if word(x)==0:
        return (a,0) if x[0]&128 else (0,b)
    return a,b

def lane(O,N,C,A,z,B):
    r0=dot(O,N);r1=dot(C,A)+z
    pts=set()
    for j in range(3):
        i,k=(p for p in range(3) if p!=j)
        det=N[i]*A[k]-N[k]*A[i]
        if not det:
            continue
        for x in B[j]:
            u=r0-N[j]*x;v=r1-A[j]*x
            q=[None]*3;q[j]=x
            q[i]=(A[k]*u-N[k]*v)/det;q[k]=(N[i]*v-A[i]*u)/det
            if all(l<=x<=h for x,(l,h) in zip(q,B,strict=True)):
                assert dot(q,N)==r0 and dot(q,A)==r1
                pts.add(tuple(q))
    return sorted(pts)

def strict_box(q,B):
    return all(l<x<h for x,(l,h) in zip(q,B,strict=True))

def clip_axial(I,O,N,C,A,R,w,B,P):
    lo,hi=I
    U=sorted(set(v for v in P if lo<=dot(A,sub(v,C))<=hi)|
             set(lane(O,N,C,A,lo,B))|set(lane(O,N,C,A,hi,B)))
    if not U:return 'noAffineStrip'
    def gap(q):
        d=sub(q,C); z=dot(d,A); r=R+w*z
        return dot(d,d)-z*z-r*r
    cert=band(B,U,C,A,R,w,gap)
    if cert is not None and strict(cert):
        return 'stripConeExcluded'
    return 'stripNotExcluded'
def test(z,O,N,C,A,R,w,B,S):
    if z is None:return 'missing'
    if z<S[0] or z>S[1]:return 'axialBoxExcludes'
    radius=R+w*z
    if radius<=0:return 'nonpositiveRadius'
    Qs=lane(O,N,C,A,z,B)
    if len(Qs)<2:return 'noStrictSegment'
    assert len(Qs)==2
    def gap(x):
        d=sub(x,C);assert dot(d,A)==z
        return dot(d,d)-z*z-radius*radius
    a,b=Qs
    middle=tuple((x+y)/2 for x,y in zip(a,b,strict=True))
    if not strict_box(middle,B):return 'boundaryOnly'
    assert dot(middle,N)==dot(a,N)
    vals=[]
    for m in (a,b):
        x=tuple((255*p+q)/256 for p,q in zip(m,middle,strict=True))
        assert strict_box(x,B)
        vals.append(gap(x))
    if vals[0]*vals[1]<0:return 'strictSignedJoint'
    if 0 in vals:return 'strictExactCandidate'
    return 'noOppositeSignAtInteriorEnds'

origin=(Q(0),)*3
pn=(Q(0),Q(1),Q(0)); ax=(Q(0),Q(0),Q(1))
bounds=((Q(9,10),Q(11,10)),(Q(-1,10),Q(1,10)),(Q(-1,10),Q(1,10)))
slice0=sorted(set(slice_vertices(bounds,origin,pn)))
assert test(Q(0),origin,pn,origin,ax,Q(1),Q(1),bounds,bounds[2])=='strictSignedJoint'
assert clip_axial((Q(2),Q(3)),origin,pn,origin,ax,Q(1),Q(1),bounds,slice0)=='noAffineStrip'
B1=((Q(2),Q(3)),bounds[1],bounds[2])
assert clip_axial(bounds[2],origin,pn,origin,ax,Q(1),Q(1),B1,
                  sorted(set(slice_vertices(B1,origin,pn))))=='stripConeExcluded'

rows=[];counts=Counter()
for f in json.load(sys.stdin):
    for r in f['list']:
        old=reference.pop(identity({**f,**r}))
        assert [old[k] for k in ('bytes','companion','chart','cone','plane')]==[r['bytes'],r['companion'],r['chart'],r['cone']['index'],r['plane']['index']]
        O,N=vals(r['plane']['O']),vals(r['plane']['N'])
        C,A=vals(r['cone']['O']),vals(r['cone']['A'])
        R,=vals(r['cone']['R']); si,=vals(r['cone']['sin']); co,=vals(r['cone']['cos'])
        xyz=bits(r['xyz']); u=bits(r['uv'][2]); at=r['uv'][0]
        assert len(u)*8==r['uv'][1]-at and len(u)*3==4*len(xyz)
        for n,z in enumerate(old.get('rows',[])):
            if not (z.get('jointExistsFromPlaneSignBracket') and z.get('ownsCoarseWord')):continue
            assert dot(A,A)==1 and R>0 and si and co>0
            cells=[signedcell(v) for v in xyz[n*3:n*3+3]]
            poly=sorted(set(slice_vertices(cells,O,N)))
            assert poly and z['limitEcho']==[['end','L']]
            end,=[v for v in r['limits'] if v and v['side']=='end']
            assert end['type']=='L' and tuple(bits(end['xyz']))==xyz[n*3:n*3+3]
            S0=(min(dot(A,sub(v,C)) for v in poly),max(dot(A,sub(v,C)) for v in poly))
            qws=u[n*4:n*4+4]
            alltests=[]
            for j,q in enumerate(qws):
                v=word(q)
                about={}
                if v is not None:
                    for nm,fac in [('rawAxis',Q(1)),('reverseAxis',Q(-1)),('cosineAxis',co),('reverseCosineAxis',-co),
                                   ('inverseCosineAxis',1/co),('reverseInverseCosineAxis',-1/co)]:
                        out=test(v*fac,O,N,C,A,R,si/co,cells,S0)
                        I=tuple(sorted(y*fac for y in signedcell(q)))
                        cellResult=clip_axial(I,O,N,C,A,R,si/co,cells,poly)
                        about[nm]=[out,cellResult]
                        counts[f'word{j}:{nm}:{out}']+=1
                        counts[f'cell{j}:{nm}:{cellResult}']+=1
                l=at+32*n+8*j
                still=any(a<=l and l+8<=b for a,b in r['coarse'])
                fit=not (v is None or v<S0[0] or v>S0[1])
                alltests.append([j,l,still,fit,about])
            rows.append([*identity({**f,**r}),n,r['cone']['index'],r['plane']['index'],alltests])
assert not reference and len(rows)==8
print(json.dumps(dict(rows=sorted(rows),counts=counts),sort_keys=True,separators=(',',':')))
