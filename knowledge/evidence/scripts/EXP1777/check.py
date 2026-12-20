from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations
import json
import sys

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def hit(a,b,c,d):
    u,v,w=sub(b,a),sub(d,c),sub(c,a)
    n=cross(u,v)
    z=dot(n,n)
    if z:
        if dot(w,n):
            return "disjoint"
        s,t=dot(cross(w,v),n),dot(cross(w,u),n)
        if 0<=s<=z and 0<=t<=z:
            return "interiorCrossing" if 0<s<z and 0<t<z else "pointContact"
        return "disjoint"
    if any(cross(w,u)):
        return "disjoint"
    axis=next(i for i,x in enumerate(u) if x)
    lo=max(min(a[axis],b[axis]),min(c[axis],d[axis]))
    hi=min(max(a[axis],b[axis]),max(c[axis],d[axis]))
    return "overlap" if lo<hi else "pointContact" if lo==hi else "disjoint"

def classify(p,closed):
    seg=list(zip(p,p[1:]))
    if any(a==b for a,b in seg):
        return "degenerateSegment",{}
    seam=p[0]==p[-1]
    kinds=Counter()
    for (i,(a,b)),(j,(c,d)) in combinations(enumerate(seg),2):
        if any(max(min(a[k],b[k]),min(c[k],d[k]))>min(max(a[k],b[k]),max(c[k],d[k])) for k in range(3)):
            continue
        kind=hit(a,b,c,d)
        adj=j==i+1 or (closed and seam and (i,j)==(0,len(seg)-1))
        if kind!="disjoint" and not (adj and kind=="pointContact"):
            kinds[kind]+=1
    return ("nonlocalIntersection" if kinds else "declaredSeamMismatch" if closed!=seam
            else "simpleClosed" if closed else "simpleOpen"),dict(sorted(kinds.items()))

O=(Q(0),Q(0),Q(0)); X=(Q(1),Q(0),Q(0)); Y=(Q(0),Q(1),Q(0)); Z=(Q(0),Q(0),Q(1))
assert hit(O,X,Y,Z)=="disjoint"
assert hit(O,X,O,Y)=="pointContact"
assert hit(O,X,X,O)=="overlap"
assert hit(O,(1,1,0),X,Y)=="interiorCrossing"
assert classify([O,X,Y,O],1)[0]=="simpleClosed"
assert classify([O,X,Y,O],0)[0]=="nonlocalIntersection"
assert classify([O,X,O],1)[1]=={"overlap":1}
assert classify([O,O,X],0)[0]=="degenerateSegment"
assert classify([O,X,Y],1)[0]=="declaredSeamMismatch"

rows=[]; counts=Counter()
payloads=defaultdict(list)
for f in json.load(sys.stdin):
    for n,a,b,at,code,nv,dm,closed,rat,ok,vals,knots in f["associations"]:
        weights=False
        if not ok:
            kind,events="domainOrArrayRefusal",{}
        else:
            controls=[tuple(Q(v) for v in vals[i:i+dm]) for i in range(0,len(vals),dm)]
            weights=rat and all(q[-1]>0 for q in controls)
            if rat and not weights:
                kind,events="nonpositiveWeight",{}
            else:
                p=[tuple(x/q[-1] for x in q[:-1]) if rat else q for q in controls]
                p=[q+(Q(0),) if len(q)==2 else q for q in p]
                kind,events=classify(p,closed)
        counts[f"{code}:{kind}"]+=1
        if ok:
            payloads[(nv,dm,closed,rat,tuple(float(v).hex() for v in vals),tuple(float(v).hex() for v in knots))].append((len(rows),code))
        rows.append([f["h"],f["code"],f["config"],f["stream"],f["frame"],f["expandedDigest"],n,a,b,at,code,nv,dm,closed,rat,kind,events])
opposed=[[[i for i,c in g if c==code] for code in (1,2)] for g in payloads.values() if {c for _,c in g}=={1,2}]
print(json.dumps({"counts":dict(sorted(counts.items())),"rows":rows,"opposedExactPayloadRows":opposed},separators=(",",":")))
