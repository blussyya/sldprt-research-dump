from collections import Counter,defaultdict
from fractions import Fraction as Q
from itertools import combinations,product
from pathlib import Path
import json,struct,sys

S=Path(sys.argv[1])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
sys.path.insert(0,str(S/'EXP2389'))
from box import cell

def sign(x):return (x>0)-(x<0)

def in_box(a,B):
    return all(x<=v<=y for v,(x,y) in zip(a,B,strict=True))

def plane_vertices(B,N):
    # In three dimensions a section vertex lies on at least two box faces.
    out=set()
    for i in range(3):
        others=[j for j in range(3) if j!=i]
        for c in product(*(B[j] for j in others)):
            r=[Q(0)]*3
            for j,x in zip(others,c,strict=True):
                r[j]=x
            d=dot(r,N)
            if N[i]:
                r[i]=-d/N[i]
                if in_box(r,B):
                    out.add(tuple(r))
            elif not d:
                for x in B[i]:
                    r[i]=x
                    out.add(tuple(r))
    return sorted(out)

def range_on_section(V,B,X,Y,d,e):
    def f(P):return dot(P,X)**2/d+dot(P,Y)**2/e
    endpoints=[f(P) for P in V]
    low=min(endpoints)
    if in_box((0,0,0),B):
        return Q(0),max(endpoints)
    # Every boundary edge is among these segments; additional segments stay in the convex section.
    for p,q in combinations(V,2):
        v=sub(q,p); A=f(v)
        if not A:
            continue
        c=dot(p,X)*dot(v,X)/d+dot(p,Y)*dot(v,Y)/e
        t=max(Q(0),min(Q(1),-c/A))
        low=min(low,f(tuple(x+t*y for x,y in zip(p,v,strict=True))))
    return low,max(endpoints)

def clip_section(B,N):
    pivot=next(i for i,v in enumerate(N) if v)
    a,b=[i for i in range(3) if i!=pivot]
    r0,r1=B[a]; s0,s1=B[b]
    polygon=[(r0,s0),(r1,s0),(r1,s1),(r0,s1)]
    v=lambda P:-(N[a]*P[0]+N[b]*P[1])/N[pivot]
    for border,side in zip(B[pivot],(1,-1),strict=True):
        out=[]
        for P,Q in zip(polygon,polygon[1:]+polygon[:1],strict=True):
            start,stop=side*(v(P)-border),side*(v(Q)-border)
            if start>=0:out.append(P)
            if start*stop<0:
                t=start/(start-stop)
                out.append(tuple(q*t+p*(1-t) for p,q in zip(P,Q,strict=True)))
        polygon=list(dict.fromkeys(out))
    out=[]
    for P in polygon:
        x=[0]*3
        x[a],x[b],x[pivot]=*P,v(P)
        out.append(tuple(x))
    return out

def ordered_extrema(V,B,X,Y,d,e):
    coords=[(dot(P,X),dot(P,Y)) for P in V]
    val=lambda x,y:x*x/d+y*y/e
    values=[val(x,y) for x,y in coords]
    if in_box((0,0,0),B):return Q(0),max(values)
    low=min(values)
    for (a,b),(c,f) in zip(coords,coords[1:]+coords[:1],strict=True):
        u,v=c-a,f-b
        p=u*u*e+v*v*d
        k=a*u*e+b*v*d
        if -p<k<0:
            low=min(low,(a*a*e+b*b*d-k*k/p)/(d*e))
    return low,max(values)

def bin0(x):
    if not x:return None
    x=abs(x);k=x.numerator.bit_length()-x.denominator.bit_length()
    return k-int(x<Q(2)**k)

T=[(Q(-1),Q(1)),(Q(-1),Q(1)),(Q(0),Q(1))]
assert len(plane_vertices(T,(0,0,1)))==4
assert range_on_section(plane_vertices(T,(0,0,1)),T,(1,0,0),(0,1,0),Q(1),Q(1))==(0,2)
T=[(Q(1),Q(2)),(Q(-1),Q(1)),(Q(-1),Q(1))]
assert len(plane_vertices(T,(0,0,1)))==4
assert range_on_section(plane_vertices(T,(0,0,1)),T,(1,0,0),(0,1,0),Q(1),Q(1))==(1,5)
assert not plane_vertices([(Q(1),Q(2))]*3,(1,1,1))
assert plane_vertices([(Q(0),Q(1))]*3,(1,1,1))==[(0,0,0)]

model=json.loads((S/'EXP2413/proof.json').read_bytes())
pins={(r['h'],r['edge']):r for r in model['rows'] if r['sameRawAffinePlane'] and
      not any(x['ellipsePlane']['cellExcludes'] for x in r['endpoints'])}
assert len(pins)==42
counts=defaultdict(Counter);out=[]
for src in json.load(sys.stdin):
    h=src['h']; source=src['group']
    for z in src.get('rims',[]):
        old=pins.pop((h,z['edge']),None)
        if old is None:continue
        assert z['status']=='joined' and src['expanded']==old['frame'] and src['stream']==old['stream']
        assert z['ellipse']==old['ellipse'] and src['config']==old['config']
        M,N,X=(v(z['source'],k)for k in ('centre','normal','x_axis'));Y=cross(N,X)
        a,=v(z['source'],'major_radius');b,=v(z['source'],'minor_radius')
        xx=dot(X,X);yy=dot(Y,Y)
        assert xx>0 and yy>0 and dot(N,X)==0 and 0<b<=a
        row=dict(h=h,g=source,c=src['code'],i=src['config'],frame=src['expanded'],edge=z['edge'],ellipse=z['ellipse'],vertices=[])
        counts[source]['edges']+=1
        for f,prior in zip(z['uses'],old['endpoints'],strict=True):
            assert (f['fin'],f['vertex'])==(prior['fin'],prior['vertex'])
            B=[tuple(v-o for v in cell(t)) for t,o in zip(f['point'],M,strict=True)]
            P=tuple(Q(struct.unpack('>d',bytes.fromhex(t))[0])-o for t,o in zip(f['point'],M,strict=True))
            V=plane_vertices(B,N)
            assert V and all(in_box(v,B) and not dot(v,N) for v in V)
            alt=clip_section(B,N)
            assert set(V)==set(alt)
            x=dict(fin=f['fin'],vertex=f['vertex'],sectionVertices=len(V),literalPlaneExact=dot(P,N)==0)
            for name,d,e in [('raw',a*a*xx*xx,b*b*yy*yy),('geometric',a*a*xx,b*b*yy)]:
                l,u=range_on_section(V,B,X,Y,d,e)
                assert (l,u)==ordered_extrema(alt,B,X,Y,d,e)
                exact=dot(P,X)**2/d+dot(P,Y)**2/e
                x[name]=dict(literalEquationSign=sign(exact-1),rangeSigns=[sign(l-1),sign(u-1)],
                             endpointDeviationBins=[bin0(l-1),bin0(u-1)])
                counts[source][name+'cellExclusions']+=bool(l>1 or u<1)
            x['bothExcluded']=all(y['rangeSigns'][0]>0 or y['rangeSigns'][1]<0 for y in (x['raw'],x['geometric']))
            counts[source]['bothEndpointCellsExcluded']+=x['bothExcluded']
            counts[source]['endpointCells']+=1
            row['vertices'].append(x)
        for name in ('raw','geometric'):
            counts[source][name+'edgeExclusions']+=any(x[name]['rangeSigns'][0]>0 or x[name]['rangeSigns'][1]<0 for x in row['vertices'])
        counts[source]['bothEdgeExclusions']+=all(any(x[name]['rangeSigns'][0]>0 or x[name]['rangeSigns'][1]<0 for x in row['vertices'])for name in ('raw','geometric'))
        out.append(row)
assert not pins
print(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':')))
