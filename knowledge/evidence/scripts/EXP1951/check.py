from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import json, lzma, sys

source = Path(sys.argv[2])
exec(compile(source.read_text().split('prior=json.load', 1)[0], str(source), 'exec'))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))

def span_data(x):
    p,d,n,nk=x['shape']
    assert not any(x['flags']) and d==2 and 1<=p<=2
    knots,m=words(x['knots']),x['mult']
    assert len(knots)==len(m) and all(not v for v in knots[nk:]+tuple(m[nk:]))
    assert all(0<v<=p+1 for v in m[:nk]) and all(a<b for a,b in pairwise(knots[:nk]))
    K=[t for t,r in zip(knots[:nk],m[:nk]) for _ in range(r)]
    pts=list(zip(*[iter(words(x['controls']))]*2))
    assert len(K)==n+p+1 and len(pts)==n
    t1,t2=[words(q)[0] for q in x['params']]
    lo,hi=sorted((t1,t2))
    assert K[p]<=lo<hi<=K[n]
    cells=[(i,max(lo,K[i]),min(hi,K[i+1])) for i in range(p,n) if max(lo,K[i])<min(hi,K[i+1])]
    assert cells[0][1]==lo and cells[-1][2]==hi and all(a[2]==b[1] for a,b in pairwise(cells))
    def calc(i,t):
        B=basis(K,p,i,t)
        xyz=tuple(dot(B,a) for a in zip(*pts))
        work=pts[i-p:i+1]
        for r in range(1,p+1):
            for j in range(p,r-1,-1):
                k=i-p+j
                u=(t-K[k])/(K[k+p-r+1]-K[k])
                work[j]=tuple(a*(1-u)+b*u for a,b in zip(work[j-1],work[j]))
        assert work[-1]==xyz
        return xyz
    return p,cells,calc,(t1,t2)

def frame(q):
    O,A,X,R=map(words,q)
    Y=cross(A,X); r,=R
    assert r>0 and all(dot(z,z)==1 for z in (A,X,Y)) and dot(A,X)==0
    return O,A,X,Y,r

def residual(u,v,k):
    base,ax,c,s=k
    co,si=trig(u)
    return add((base+ax*v,base+ax*v),add(mul(co,c),mul(si,s)))

def point_plane(P,O,N):
    v=dot(sub(P,O),N)
    z=v*v/dot(N,N)
    return [sg(v),pow2(z)//2 if z else None]

f,=json.load(sys.stdin)
old=next(x for x in json.load(lzma.open(sys.argv[1])) if x['h']==f['h'])
previous={(h,e,fi):[c,d,t,s,m] for h,c,d,e,fi,t,s,m in json.load(open(sys.argv[3]))}
out=[]
for e,b,_,trims in f['edges']:
    data=[(t,t.pop()) for t in trims]
    if e not in (531,542):
        assert not any(x is not None for _,x in data)
        continue
    (c,x), (l,z)=sorted(data,key=lambda t:t[0][6])
    assert [c[6],l[6]]==['CYLINDER','PLANE'] and c[:2]==l[:2][::-1]
    code,digest,trim,surf,meta=previous[f['h'],e,c[0]]
    assert (code,digest,trim,surf)==(f['code'],f['expandedDigest'],c[2],c[5])
    assert meta['degree']==2 and meta['finiteCut']=='requires exactly one constant coordinate'
    assert meta['continuousLiteralUV'] and meta['spSensePredictsOrder']
    uv=x['uv']
    _,cells,calc,order=span_data(uv)
    O,A,X,Y,r=frame(x['host'])
    S,N,_=map(words,z['plane'])
    signs=(dot(sub(O,S),N),dot(A,N),r*dot(X,N),r*dot(Y,N))
    assert dot(N,N)>0
    endpoints=[calc(cells[0][0],cells[0][1]),calc(cells[-1][0],cells[-1][2])]
    if order[1]<order[0]:
        endpoints.reverse()
    assert all(a[1]==bb[0] for a,bb in pairwise([(calc(i,a),calc(i,b)) for i,a,b in cells]))
    assert signs[1]==signs[3]==0 and signs[2]<0 and 0<signs[0]<-signs[2]
    pi_lo,pi_hi=pi_bracket()
    rs=[]
    for i,a,beta in cells:
        uv0,uv1,uv2=[calc(i,k) for k in (a,(a+beta)/2,beta)]
        # Values at local t=0, 1/2, 1 determine each quadratic's degree.
        degree=[2 if x0-2*x1+x2 else 1 if x0!=x2 else 0 for x0,x1,x2 in zip(uv0,uv1,uv2)]
        Xv,_=degree
        # Both plane-contact angles are isolated because 0 < D/K < 1.
        no_open_arc=Xv>0
        a0,am,a1=(q[0] for q in (uv0,uv1,uv2))
        poly2=2*(a1+a0-2*am)
        poly1=a1-a0-poly2
        d0,d1=poly1,poly1+2*poly2
        monotone=sg(a1-a0) if d0*d1>=0 and a0!=a1 else 0
        # Bernstein controls enclose the entire angular image of this cell.
        umin,umax=min(a0,a0+poly1/2,a1),max(a0,a0+poly1/2,a1)
        phase=None
        for q in range(-2,3):
            o=sorted((2*q*pi_lo,2*q*pi_hi))
            left=max((2*q-1)*pi_lo,(2*q-1)*pi_hi)
            right=min((2*q+1)*pi_lo,(2*q+1)*pi_hi)
            if left<umin<=umax<right:
                phase=(q,o)
                break
        possible_root_count=None
        end_sign=[]
        for u,v in (uv0,uv2):
            a_box,b_box=residual(u,v,signs)
            end_sign.append(1 if a_box>0 else -1 if b_box<0 else 0)
        side=None
        if monotone and phase is not None and all(end_sign):
            _,(offset_lo,offset_hi)=phase
            side=[-1 if u<offset_lo else 1 if u>offset_hi else 0 for u in (a0,a1)]
            if all(side) and side[0]!=side[1]:
                # At U=2q*pi the residual is D-K<0; each half has one cosine flank.
                possible_root_count=sum(q>0 for q in end_sign)
            elif side[0]==side[1] and side[0] or phase[0]==0 and (a0==0 or a1==0):
                possible_root_count=int(end_sign[0]!=end_sign[1])
        mids=[]
        for fraction in (Q(1,4),Q(1,2),Q(3,4)):
            u,v=calc(i,a+(beta-a)*fraction)
            w=residual(u,v,signs)
            if w[0]>0 or w[1]<0:
                lo,hi=sorted(map(abs,w))
                g=sg(w[0])
                lo2=lo*lo/dot(N,N); hi2=hi*hi/dot(N,N)
                mids.append([str(fraction),g,pow2(lo2)//2,pow2(hi2)//2+1])
        assert no_open_arc
        rs.append({'cell':i,'uvDegree':degree,'angularEndpointSigns':[sg(a0),sg(a1)],
                   'angularMonotonicity':monotone,
                   'angularPhaseTurn':None if phase is None else phase[0],'angularEndpointSideRelativeToTrough':side,'planeResidualEndpointSigns':end_sign,
                   'exactInteriorContactCountIfMonotone':possible_root_count,'interiorPlaneDistanceBands':mids})
    boxes=[point_boxes(u,v,O,A,X,Y,r) for u,v in endpoints]
    own=[norm_bands(box_dist2(bb,words(q))) for bb,q in zip(boxes,x['xyz'])]
    fin=[norm_bands(box_dist2(bb,words(q))) for bb,q in zip(boxes,x['fin'])]
    out.append({'edge':e,'body':b,'cylinderFinTrimFaceSurface':c[:6],
                'planeFinTrimFaceSurface':l[:6],
                'parameterOrder':sg(order[1]-order[0]),'senses':uv['senses'],
                'planeCoefficientsSigns':list(map(sg,signs)), 'cells':rs,
                'ownTrimEndpointDistanceBands':own,'ownOrderedFINEndpointDistanceBands':fin,
                'cylinderSavedTrimThenFINPlane': [point_plane(words(q),S,N) for q in x['xyz']+x['fin']],
                'peerSavedTrimThenFINPlane':[point_plane(words(q),S,N) for q in z['xyz']+z['fin']]})
assert f==old and len(out)==2
print(json.dumps({'h':f['h'],'code':f['code'],'config':f['config'],'streamDigest':f['streamDigest'],'expandedDigest':f['expandedDigest'],
                  'edges':sorted(out,key=lambda a:a['edge'])},sort_keys=True,separators=(',',':')))
