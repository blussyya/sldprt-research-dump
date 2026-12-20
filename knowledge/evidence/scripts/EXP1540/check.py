"""Check exact azimuth sectors on the fixed EXP-1536 contact branch."""
from collections import Counter
from fractions import Fraction as F
import json
import lzma
import math
import struct
import sys


with lzma.open(sys.argv[1], 'rt') as src:
    known = {(r['h'], r['config'], r['edge']): r for r in json.load(src) if 'vertices' in r}


def f(w):
    return F(struct.unpack('<d', bytes.fromhex(w))[0])


def vec(w):
    return list(map(f,w))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return [x-y for x,y in zip(a,b)]


def cross(a,b):
    return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]


def sense(s):
    assert s in ('+','-')
    return 1 if s=='+' else -1


def sign(w):
    return (w>0)-(w<0)


def check(p,row):
    A,C=vec(p['c']['a']),vec(p['c']['p'])
    K=dot(A,A)
    assert K>0
    def r(x):
        z=sub(x,C)
        return sub(z,[a*dot(z,A)/K for a in A])
    def det(u,v):
        return dot(A,cross(u,v))
    def delta(u,v):
        return math.atan2(float(det(u,v))/math.sqrt(float(K)),float(dot(u,v)))
    def classify(u,x,v,d):
        t,s=d*det(u,x),d*det(x,v)
        if t==0 and dot(u,x)>0:return 'start ray'
        if s==0 and dot(x,v)>0:return 'end ray'
        return 'inside' if t>0 and s>0 else 'outside'
    d=-row['branch']*(1 if row['slot']==0 else -1)*sense(p['spinOrder'][0])*sense(p['spinOrder'][1])
    ed=d*sense(p['orientation'][0])
    V=[r(vec(x)) for x in p['edgeEnds']]
    assert ed*det(*V)>0
    edgeAlongLimits=V if ed==d else V[::-1]
    sectors={}
    for l,c in [('bEnds','chart'),('sEnds','spineChart')]:
        a,b=(r(vec(z['vec'][0])) for z in p[l])
        assert d*det(a,b)>0
        Fp=[r(vec(x)) for x in p[c]]
        result=[classify(a,z,b,d) for z in Fp]
        assert all(d*det(x,y)>0 for x,y in zip(Fp,Fp[1:]))
        assert all((-d)*det(x,y)<0 for x,y in zip(Fp,Fp[1:]))
        inside=sum(z=='inside' for z in result)
        assert inside
        q=sectors[l]={'spanMradRounded':round(d*1000*delta(a,b)),
                      'exactChartLocations':dict(Counter(result)),
                      'positiveChartSteps':len(Fp)-1,'oppositeDirectionChartSteps':0,
                      'chartInteriorExcludedByComplement':inside}
        if l=='bEnds':
            q['rawEdgeLimitRayLocations']=[classify(a,z,b,d) for z in edgeAlongLimits]
            q['edgeCutOffsetPradRounded']=[round(d*10**12*delta(x,y)) for x,y in zip((a,b),edgeAlongLimits)]
            q['edgeSectorInteriorChartLocations']=dict(Counter(classify(V[0],z,V[1],ed) for z in Fp))
            q['edgeSectorsSameRays']=all(det(x,y)==0 and dot(x,y)>0 for x,y in zip((a,b),edgeAlongLimits))
    adjacent=[]
    for i,pair in enumerate(p['adjacent']):
        for j,e in enumerate(pair):
            assert e['sameLoop'] and e['reciprocity']
            ends=e['vertex']
            k=(j if i==0 else 1-j)
            assert ends[1-j]==e['v'+str(k)]
            q={'fin':e['rawIndex'],'edge':e['edge'],'curve':e['curve'],'oppositeSupport':e['support'],'ownerEdgeEndpoint':k}
            if e['line'] is not None and e['support']=='PLANE':
                P,N=vec(e['surfaceWords']['p']),vec(e['surfaceWords']['a'])
                L,S=vec(e['line']['p']),vec(e['line']['d'])
                X=vec(p['edgeEnds'][k]); R=f(p['c']['r'])
                q.update(axisParallelPlane=dot(A,N)==0,planeContainsAxis=dot(A,N)==0 and dot(sub(C,P),N)==0,
                         sourceLineParallelAxis=not any(cross(A,S)),
                         sourceLineOnPlane=dot(S,N)==0 and dot(sub(L,P),N)==0,
                         sourceVertexOnPlane=dot(sub(X,P),N)==0,
                         exactCylinderGenerator=not any(cross(A,S)) and dot(r(L),r(L))==R*R)
            adjacent.append(q)
    return {'h':p['h'],'config':p['config'],'code':p['code'],'group':p['group'],'edge':p['edge'],'curve':p['curve'],
            'limitTypes':row['limitTypes'],'spineDirectedAzimuth':d,'positiveEdgeDirectedAzimuth':ed,'sectors':sectors,
            'adjacent':adjacent,'attributeNames':[q['fields'] for q in p['attributes']],
            'sourceLimitProximity':{k:row[k] for k in ('vertices','boundaryLimits','spineLimits')},
            'storedWrapCountWitness':False,'exactFiniteTrimAccepted':False}


out=[]
for line in sys.stdin:
    p=json.loads(line)
    key=(p['h'],p['config'],p['edge'])
    if key in known:out.append(check(p,known.pop(key)))
assert not known and len(out)==8
print(json.dumps(sorted(out,key=lambda z:(z['h'],z['edge'])),sort_keys=True,separators=(',',':')))
