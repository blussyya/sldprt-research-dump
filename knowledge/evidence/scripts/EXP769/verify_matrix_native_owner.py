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
    return a[0]==b[0] and tuple(a[1:4])==tuple(b[1:4]) and curve(a[4],b[4],x) and points(a[5],b[5],x)
def loop(a,b,x):
    return len(a)==len(b) and any(all(edge(p,q,x) for p,q in zip(a,b[j:]+b[:j])) for j in range(len(b)))
def face(a,b,x):
    return (tuple(a[1:4])==tuple(b[1:4]) and surface(a[4],b[4],x) and len(a[5])==len(b[5]) and
            all(sum(loop(l,r,x) for r in b[5])==1 for l in a[5]))
def zones(L):
    m={r[1]:r for r in L}
    assert len(m)==len(L)==26
    return m
def match(reference,rows,x):
    faces=zones(rows)
    return sum(fid in faces and face(selected,faces[fid],x) for fid,selected in reference.items())

D=json.load(open(sys.argv[1]))['rows']
helpers=[r for r in json.load(open(sys.argv[2]))['rows'] if r[-1] is not None]
cfgs={q[0]:q for q in json.load(open(sys.argv[3]))['rows']}
checked=[]
for d,i,code,a,p,q,z,groups,comp,scope in helpers:
    name,saved_link,feature,earlier,own_at,owner=scope
    classes=dict(cfgs[name][7])
    outer,inner,base,end,body_face,count,words,first,second=comp
    assert classes[outer&0x7fff]=='moCompSolidBody_c' and classes[inner&0x7fff]=='moUnitComponent_c'
    match_atom,=[v for v in cfgs[name][-1][8] if v[2]==first]
    assert first==second==words[0]==111 and feature==139 and owner==163
    checked.append([d,i,a,z,base,body_face,match_atom[:4],feature,earlier,owner])
assert len(checked)==4
assert [c for c,v in D]==[0,1,2,3]
R=zones(D[0][1][0][8])
counts=Counter()
out=[]
for c,states in D:
 for phase,i,bodies,groups,stations,stations8,cylinders,attrs,records in states:
    atom=[body for body,t,n in attrs if t=='ATOM_ID_2001' and n==[111]]
    modifier=[body for body,t,n in attrs if t=='LAST_BODY_MODIFYING_FEATURE_ID' and n==[139]]
    counts['states']+=1
    counts['statesWithAtom111']+=bool(atom)
    counts['statesWithDifferentAtomCandidate']+=any(t=='ATOM_ID_2001' and n==[112] for _,t,n in attrs)
    counts['nativeBodyMatchesFeature139']+=len(atom)==1 and atom==modifier
    assert len(atom)<=1
    if atom:
        assert {x[0] for x in records}==set(atom)
        nominal=match(R,records,0.0); shifted=match(R,records,1e-6)
        counts['facesChecked']+=len(records)
        counts['facesMatchingAt1nm']+=nominal
        counts['wholeBodiesMatchingAt1nm']+=nominal==len(records)
        counts['shiftedWholeBodyMatches']+=shifted==len(records)
        assert len(records)==26
        out.append([c,phase,i,atom[0],modifier,nominal,shifted])
    counts['twelveAxisCandidates']+=len(stations8)==12
    if len(stations8)==12:
        owners={q[2] for _,x in stations8 for q in x}
        counts['twelveAxisWrongAtom']+=bool(owners) and owners.isdisjoint(atom)
        counts['twelveAxisKnownUnrelatedAtom']+=any(
            body in owners and t=='ATOM_ID_2001' and n in ([110],[125]) for body,t,n in attrs)
assert counts['statesWithAtom111']==counts['nativeBodyMatchesFeature139']==counts['wholeBodiesMatchingAt1nm']
print(json.dumps(dict(counts=counts,rows=out,featureScopes=checked),indent=2,sort_keys=True))
