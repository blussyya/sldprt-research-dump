"""Test whether the same literal plane point can round to all five stored words."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache
from itertools import combinations
from math import inf, isfinite, nextafter
import json
import lzma
import struct
import sys

mode = sys.argv[1]
assert mode in ('original','net')
def words(h):
    return tuple(h[i:i+16] for i in range(0,len(h),16))
@cache
def raw(w):
    return struct.unpack('>d',bytes.fromhex(w))[0]
@cache
def regular(w):
    return w!='c2bc928f996e0000' and all(isfinite(z) for z in (raw(w),nextafter(raw(w),inf),nextafter(raw(w),-inf)))
@cache
def v(w):
    return Q(raw(w))
@cache
def cell(w):
    x = raw(w)
    lo,hi = (Q(nextafter(x,-inf))+Q(x))/2,(Q(nextafter(x,inf))+Q(x))/2
    if x == 0:
        return (lo,Q(0)) if w.startswith('8') else (Q(0),hi)
    return lo,hi
def signword(w):
    return f'{int(w[0],16)^8:x}'+w[1:]
def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))
def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def same_round(x,w):
    lo,hi=cell(w)
    if x in (lo,hi) and not (x==0 and raw(w)==0):
        return int(w[-1],16)%2==0
    if x==0 and raw(w)==0:
        return not w.startswith('8')
    return lo<x<hi
def clip(poly,a,b,c):
    out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        x=a*p[0]+b*p[1]-c
        y=a*q[0]+b*q[1]-c
        if x<=0:
            out.append(p)
        if (x<0<y) or (y<0<x):
            out.append(tuple((x*t-y*s)/(x-y) for s,t in zip(p,q,strict=True)))
    return list(dict.fromkeys(out))
def project(O,X,Y,uv):
    return tuple(o+uv[0]*x+uv[1]*y for o,x,y in zip(O,X,Y,strict=True))
def in_cells(O,X,Y,B,uv):
    (a,b),(c,d)=map(cell,uv)
    poly=[(a,c),(b,c),(b,d),(a,d)]
    for o,x,y,(lo,hi) in zip(O,X,Y,B,strict=True):
        poly=clip(poly,x,y,hi-o)
        if not poly:return 'excluded'
        poly=clip(poly,-x,-y,o-lo)
        if not poly:return 'excluded'
    m=tuple(sum(t[i] for t in poly)/len(poly) for i in range(2))
    p=project(O,X,Y,m)
    assert a<=m[0]<=b and c<=m[1]<=d and all(lo<=x<=hi for x,(lo,hi) in zip(p,B,strict=True))
    if a<m[0]<b and c<m[1]<d and all(lo<x<hi for x,(lo,hi) in zip(p,B,strict=True)):
        return 'strict'
    return 'closedOnly'

def exact_feasible(O,X,Y,B,uv):
    (a,b),(c,d)=map(cell,uv)
    G=[(1,0,b),(-1,0,-a),(0,1,d),(0,-1,-c)]
    for o,x,y,(lo,hi) in zip(O,X,Y,B,strict=True):
        G.extend([(x,y,hi-o),(-x,-y,o-lo)])
    for (a,b,c),(d,e,f) in combinations(G,2):
        D=a*e-b*d
        if D:
            u,v=(c*e-b*f)/D,(a*f-c*d)/D
            if all(a*u+b*v<=c for a,b,c in G):
                return True
    return False

def orthonormal_plane(t):
    if t['type']!='PLANE':return None
    m=t['scalar']
    keys=('pvec','normal','x_axis')
    if not all(k in m for k in keys):return None
    w=[words(m[k][2]) for k in keys]
    if not all(regular(x) for y in w for x in y):return None
    O,N,X=[tuple(map(v,z)) for z in w]
    Y=cross(N,X)
    if not (dot(N,N)==dot(X,X)==dot(Y,Y)==1 and dot(N,X)==0):return None
    return O,N,X,Y

Z,Q1=Q(0),Q(1)
assert clip([(Z,Z),(Q1,Z),(Q1,Q1),(Z,Q1)],Q1,Z,Z)==[(Z,Z),(Z,Q1)]
assert clip([(Z,Z),(Q1,Z),(Q1,Q1),(Z,Q1)],Q1,Z,-Q1)==[]
prior={}
coarse={}
if mode=='original':
    prior={(f['h'],f['stream'],f['frame']):f for f in json.load(lzma.open(sys.argv[3]))['frames']}
    for line in lzma.open(sys.argv[2],'rt'):
        h,s,f,spans=json.loads(line)
        coarse[h,s,f]={q for a,b,k,_ in spans if k=='INTERSECTION_DATA.values' for q in range(a,b)}
counts=Counter()
frame_rows=[]
coarse_rows=[]
for f in json.load(sys.stdin):
    key=(f['h'],f['stream'],f['frame'])
    r={}
    if mode=='original':
        p=prior.pop(key)
        assert p['streamDigest']==f['streamDigest'] and p['expandedDigest']==f['expandedDigest']
        r={q['curve']:q for q in p['records']}
        curves=f['curves']
    else:
        C,D=f['C'],f['data']
        curves=[]
        for c,d in zip(C,D,strict=True):
            carriers=[dict(id=s['index'],type=s['kind'],scalar={k:[q['at'],q['end'],q['word']] for k,q in s['raw'].items()}) for s in c['surfaces']]
            pos=c['chart']['position']
            uv=d['values']
            curves.append(dict(id=c['index'],chartId=c['chart']['index'],dataId=d['index'],
               support=[[s['id'],s['type']] for s in carriers],kind=d['type'],count=c['chart']['n'],unique=c['unique'],carriers=carriers,
               data=[uv['at'],uv['end'],uv['word']],chart=[pos['at'],pos['end'],pos['word']]))
    frame=Counter()
    all_planes={}
    for rc in curves:
        if not rc['unique']:continue
        for src in rc['carriers']:
            form=orthonormal_plane(src)
            if form is not None:
                assert all_planes.setdefault(src['id'],form)==form
    for c in curves:
        d=r.pop(c['id'],None)
        if mode=='original':
            assert d and [d['chart'],d['data'],d['uvType'],d['sampleCount'],d['surfaceOrder'],d['dataRange'],d['positionRange']]==[
                c['chartId'],c['dataId'],c['kind'],c['count'],c['support'],c['data'][:2],c['chart'][:2]]
        n=c['count']
        off,end,buf=c['data']
        if c['kind']!=4 or end-off!=32*n or c['chart'][1]-c['chart'][0]!=24*n:
            continue
        if not any(t['type']=='PLANE' for t in c['carriers']):continue
        frame['candidateRecords']+=1
        if not c['unique']:
            frame['refusedMultipleOwners']+=1
            continue
        vs=words(buf)
        xyz=words(c['chart'][2])
        for slot,t in enumerate(c['carriers']):
            if t['type']!='PLANE':continue
            m=t['scalar']
            if not all(k in m for k in ('pvec','normal','x_axis')):
                frame['refusedSourceFields']+=1
                continue
            w=[words(m[k][2]) for k in ('pvec','normal','x_axis')]
            if not all(regular(x) for y in w for x in y):
                frame['refusedSourceFields']+=1
                continue
            O,N,X=[tuple(map(v,z)) for z in w]
            Y=cross(N,X)
            if not (dot(N,N)==dot(X,X)==dot(Y,Y)==1 and dot(N,X)==0):
                frame['refusedNonorthonormal']+=1
                continue
            frame['orthonormalOwnedPlane']+=1
            for j in range(n):
                full=vs[4*j:4*j+4]
                p=xyz[3*j:3*j+3]
                if not all(map(regular,[*full,*p])):
                    frame['refusedNonfiniteOrNullRow']+=1
                    continue
                ix=4*j+2*slot; uv=vs[ix:ix+2]
                scopes=[]
                if mode=='original':
                    mask=[all(x in coarse.get(key,set()) for x in range(off+8*(ix+i),off+8*(ix+i+1))) for i in range(2)]
                    scopes=['coarse'+str(sum(mask))]
                    if j in d['exactPlaneReconstructionRows'].get(str(slot),[]):
                        scopes.append('earlierExactControl')
                else:
                    scopes=['holdout']
                P=tuple(map(v,p))
                xy=tuple(map(v,uv))
                B=list(map(cell,p))
                own=in_cells(O,X,Y,B,uv)
                R=project(O,X,Y,xy)
                on=dot(tuple(x-o for x,o in zip(P,O,strict=True)),N)==0
                exact=R==P
                rounded=all(same_round(x,w) for x,w in zip(R,p,strict=True))
                assert own!='excluded' or not exact and not rounded
                if 'earlierExactControl' in scopes:
                    assert exact and own!='excluded'
                if mode=='original' and (scopes[0]!='coarse0' or
                      'earlierExactControl' in scopes or own!='excluded' and not rounded and not exact):
                    assert exact_feasible(O,X,Y,B,uv)==(own!='excluded')
                    frame['independentVertexEnumeration']+=1
                if mode=='original' and scopes[0]!='coarse0':
                    alternate=next(((i,pl) for i,pl in sorted(all_planes.items())
                                   if i!=t['id'] and pl!=(O,N,X,Y)),None)
                    wrong=None
                    if alternate:
                        i,(o,nw,x,y)=alternate
                        wrong=[i,in_cells(o,x,y,B,uv)]
                    coarse_rows.append([*key,c['id'],c['chartId'],c['dataId'],t['id'],slot,j,
                                        [off+8*ix,off+8*(ix+2)],own,on,wrong])
                alt={'oppositePair':full[2*(1-slot):2*(1-slot)+2],'swap':uv[::-1],
                     'negateU':(signword(uv[0]),uv[1]),'negateV':(uv[0],signword(uv[1]))}
                for shift in [-4,-2,2,4]:
                    start=ix*8+shift
                    if 0<=start and start+16<=n*32:
                        alt['shift'+str(shift)]=words(buf[start*2:(start+16)*2])
                for scope in scopes:
                    frame[scope+'.rows']+=1
                    frame[scope+'.joint.'+own]+=1
                    frame[scope+'.zeroU']+=not xy[0]
                    frame[scope+'.zeroV']+=not xy[1]
                    frame[scope+'.joint.'+own+('.onPlane' if on else '.offPlane')]+=1
                    frame[scope+'.exactXYZ']+=exact
                    frame[scope+'.roundedXYZ']+=rounded
                    frame[scope+'.literalOnPlane']+=on
                    frame[scope+'.jointNontrivial']+=own!='excluded' and not rounded and not exact
                    for label,pair in alt.items():
                        if pair==uv or not all(map(regular,pair)):continue
                        z=in_cells(O,X,Y,B,pair)
                        frame[scope+'.'+label+'.'+z]+=1
                        if own!='excluded' and z!='excluded':
                            frame[scope+'.'+label+'.ambiguous']+=1
                            if label in ('negateU','negateV') and xy[0 if label=='negateU' else 1]==0:
                                frame[scope+'.'+label+'.ambiguousZero']+=1
    assert not r
    counts.update(frame)
    if frame:
        frame_rows.append([*key,f['streamDigest'],f['expandedDigest'],dict(sorted(frame.items()))])
assert not prior
print(json.dumps(dict(mode=mode,counts=dict(counts),frames=frame_rows,coarseRows=coarse_rows),sort_keys=True,separators=(',',':')))
