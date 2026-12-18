from collections import Counter
import json,math,sys

T=1e-9
A=1e-11
def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):
    return sum(x*y for x,y in zip(a,b))
def close(a,b):
    return math.dist(a,b)<=T
def shift(a,x):
    return (a[0]+x,*a[1:])
def parallel(a,b):
    return math.hypot(*cross(a,b))<=A
def one_axis(a,v,b,w,x):
    return parallel(v,w) and math.hypot(*cross(diff(shift(a,x),b),w))<=T
def surface(a,b,x):
    if a['type']!=b['type']:return False
    if a['type']=='plane':
        return parallel(a['n'],b['n']) and abs(dot(diff(shift(a['p'],x),b['p']),b['n']))<=T
    if a['type']=='cylinder':
        return abs(a['r']-b['r'])<=T and one_axis(a['p'],a['a'],b['p'],b['a'],x)
    raise ValueError(a['type'])
def curve(a,b,x):
    if a['type']!=b['type']:return False
    if a['type']=='line':return one_axis(a['p'],a['d'],b['p'],b['d'],x)
    if a['type']=='circle':return close(shift(a['c'],x),b['c']) and parallel(a['n'],b['n']) and abs(a['r']-b['r'])<=T
    raise ValueError(a['type'])
def points(a,b,x):
    if a is None or b is None:return a is b
    if len(a)!=len(b):return False
    def match(p,q):
        return p is q if p is None or q is None else close(shift(p,x),q)
    return any(all(match(p,q) for p,q in zip(a,z)) for z in (b,b[::-1]))
def edge(a,b,x):
    return tuple(a[1:4])==tuple(b[1:4]) and curve(a[4],b[4],x) and points(a[5],b[5],x)
def loop(a,b,x):
    return len(a)==len(b) and any(all(edge(p,q,x) for p,q in zip(a,b[j:]+b[:j])) for j in range(len(b)))
def face(a,b,x):
    return (tuple(a[1:4])==tuple(b[1:4]) and surface(a[4],b[4],x) and len(a[5])==len(b[5]) and
            all(sum(loop(l,r,x) for r in b[5])==1 for l in a[5]))
(c,history),=json.load(open(sys.argv[1]))['rows']
assert c==0
scope=json.load(open(sys.argv[2]))
rows=[]
for phase,stage,attrs,faces in history:
    if not faces:
        continue
    body,=set(r[0] for r in faces)
    atom,=[v[0] for q,t,v in attrs if q==body and t=='ATOM_ID_2001']
    modify,=[v[0] for q,t,v in attrs if q==body and t=='LAST_BODY_MODIFYING_FEATURE_ID']
    ref,=[v[0] for q,t,v in attrs if q==body and t=='BODY_MATCH']
    rows.append([phase,stage,body,atom,modify,ref,faces])
assert len(rows)==2
after,before=rows
assert (after[3],before[3])==tuple(scope['nativeAtomPair'])
assert after[2]==before[2] and after[5]==before[5]
def index(L):
    F={r[1]:r for r in L}
    assert len(F)==len(L)
    return F
S,T0=map(index,(before[6],after[6]))
common=S.keys()&T0.keys()
matched=sorted(fid for fid in common if face(S[fid],T0[fid],0))
shifted=sorted(fid for fid in common if face(S[fid],T0[fid],1e-6))
print(json.dumps(dict(stream=scope['stream'],states=len(history),
    bodyHistory=[v[:6]+[len(v[6])] for v in rows],
    commonFaceIds=sorted(common),sameGeometryFaces=matched,
    shiftedGeometryFaces=shifted,
    sameSupports=sorted(fid for fid in common if surface(S[fid][4],T0[fid][4],0)),oldOnly=sorted(S.keys()-T0.keys()),
    laterOnly=sorted(T0.keys()-S.keys())),indent=2,sort_keys=True))
