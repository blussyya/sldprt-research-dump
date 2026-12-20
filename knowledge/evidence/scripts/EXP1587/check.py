"""Check complete exact planar shells for forbidden face intersections."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import combinations
import json
import sys

def vec(v):return tuple(map(F,v))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def on_seg(p,a,b):
    return not any(cross(sub(p,a),sub(b,a))) and dot(sub(p,a),sub(p,b))<=0

def winding(P,A,k):
    q=[tuple(x for j,x in enumerate(v) if j!=k) for v in A]
    a,b=[x for j,x in enumerate(P)if j!=k]
    n=0
    for u,v in zip(q,q[1:]+q[:1]):
        d=(v[0]-u[0])*(b-u[1])-(v[1]-u[1])*(a-u[0])
        if not d and min(u[0],v[0])<=a<=max(u[0],v[0])and min(u[1],v[1])<=b<=max(u[1],v[1]):
            return 0
        if u[1]<=b<v[1] and d>0:n+=1
        if v[1]<=b<u[1] and d<0:n-=1
    return 1 if n else -1

def in_face(P,f):
    k=next(i for i,x in enumerate(f['N']) if x)
    tests=[winding(P,A,k)for A in f['polys']]
    t=tests[f['outer']]
    if t<0:return False
    if t==0:return True
    return all(x<=0 for i,x in enumerate(tests) if i!=f['outer'])

def cuts(seg,plane0):
    out=[]
    for a,b in seg:
        x,y=(dot(plane0['N'],sub(p,plane0['O']))for p in (a,b))
        if not x:out.append(a)
        if not y:out.append(b)
        if x*y<0:out.append(add(a,mul(sub(b,a),x/(x-y))))
    return out

# Two transverse rectangles meet on an exact interval, including its endpoints.
def face_example(points, n):
    A=list(map(vec,points))
    return dict(N=vec(n),O=A[0],polys=[A],outer=0,seg=list(zip(A,A[1:]+A[:1])))
_z=face_example([(0,0,0),(4,0,0),(4,4,0),(0,4,0)],(0,0,1))
_x=face_example([(2,1,-1),(2,3,-1),(2,3,1),(2,1,1)],(1,0,0))
_line0=cuts(_z['seg'],_x)
_line1=cuts(_x['seg'],_z)
assert set(_line0)=={vec((2,0,0)),vec((2,4,0))}
assert set(_line1)=={vec((2,1,0)),vec((2,3,0))}
assert in_face(vec((2,2,0)),_z) and in_face(vec((2,2,0)),_x)
assert not in_face(vec((2,4,0)),_x)
assert on_seg(vec((2,2,0)),vec((2,1,0)),vec((2,3,0)))
assert not on_seg(vec((2,4,0)),vec((2,1,0)),vec((2,3,0)))

def connected(A):
    if not A:return False
    x=next(iter(A)); V={x}; q=[x]
    for r in q:
        for s in A[r]:
            if s not in V:V.add(s);q.append(s)
    return len(V)==len(A)

def audit(r):
    p={k:r[k] for k in ('h','group','code','config','status')}
    if r['status']!='eligible exact source plane shell':
        if 'face'in r:p['face']=r['face']
        return p
    X={i:vec(x)for i,x in r['points']}
    use=defaultdict(list)
    incident=defaultdict(set)
    by_edge={};faces=[]
    for f in r['faces']:
        ids=defaultdict(set)
        G=[[[e,X[a],X[b]]for e,a,b in l]for l in f['loops']]
        for l in f['loops']:
            for e,a,b in l:
                use[e].append(f['id']);incident[a].add(f['id']);incident[b].add(f['id'])
                ids['E'].add(e);ids['V'].add(a);ids['V'].add(b)
                if e in by_edge:assert by_edge[e]==(b,a)
                else:by_edge[e]=(a,b)
        faces.append(dict(id=f['id'],N=vec(f['n']),O=vec(f['O']),outer=f['outer'],
                          V=ids['V'],E=ids['E'],seg=[(a,b)for l in G for _,a,b in l],
                          polys=[[a for _,a,_ in l]for l in G],digests=f['loopDigests']))
    adj={f['id']:set()for f in faces};links={id:{k:[]for k in f}for id,f in incident.items()}
    for e,(a,b) in by_edge.items():
        assert len(use[e])==2 and use[e][0]!=use[e][1]
        c,d=use[e];adj[c].add(d);adj[d].add(c)
        for v in (a,b):links[v][c].append(d);links[v][d].append(c)
    if not connected(adj):return {**p,'status':'multiple shell components'}
    if set(incident)!=set(X):return {**p,'status':'unused native vertices'}
    for id,L in links.items():
        if len(L)<3 or not all(len(v)==len(set(v))==2 for v in L.values())or not connected(L):
            return {**p,'status':'vertex link not one cycle','vertex':id}
    orient=sum(dot(A[0],cross(b,c))for f in faces for A in f['polys']
               for b,c in zip(A[1:-1],A[2:]))
    if orient<=0:return {**p,'status':'signed source shell volume not positive'}
    checks=Counter()
    for f,g in combinations(faces,2):
        n0,n1=f['N'],g['N']
        U=cross(n0,n1)
        checks['facePairs']+=1
        if not any(U):
            if dot(n0,sub(g['O'],f['O']))==0:
                return {**p,'status':'coplanar face pair left outside scope','faces':[f['id'],g['id']]}
            checks['disjointParallel']+=1
            continue
        a=cuts(f['seg'],g); b=cuts(g['seg'],f)
        if not a or not b:
            checks['planeLineMissesFace']+=1
            continue
        k=next(i for i,x in enumerate(U)if x)
        z0=a[0];z=z0[k]
        ns=sorted({P[k]for P in a+b})
        commonV=f['V']&g['V']
        commonE=f['E']&g['E']
        for j,s in enumerate(ns):
            for u,event in [(s,True)]+([]if j+1==len(ns)else [((s+ns[j+1])/2,False)]):
                P=add(z0,mul(U,(u-z)/U[k]))
                assert dot(f['N'],sub(P,f['O']))==dot(g['N'],sub(P,g['O']))==0
                checks['pointEvents' if event else 'openIntervals']+=1
                if not (in_face(P,f) and in_face(P,g)):continue
                allowedEdge=any(on_seg(P,*[X[i]for i in by_edge[e]])for e in commonE)
                if allowedEdge:
                    checks['allowedCommonEdgeContacts']+=1
                elif event and any(P==X[i]for i in commonV):
                    checks['allowedCommonVertexContacts']+=1
                else:
                    return {**p,'status':'nonincident exact contact or crossing','faces':[f['id'],g['id']],'event':event}
    return {**p,'status':'exact embedded whole planar solid','checks':checks,'faces':len(faces),
            'edges':len(by_edge),'vertices':len(X),'nontrivialVertexLinks':len(links),
            'nativeLoopDigests':[[f['id'],f['digests']]for f in faces],
            'eulerCharacteristic':len(X)-len(by_edge)+sum(2-len(f['polys'])for f in faces)}

print(json.dumps([audit(r)for r in json.load(sys.stdin)],sort_keys=True,separators=(',',':')))
