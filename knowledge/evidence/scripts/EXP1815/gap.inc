from math import isqrt

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))
def step(a,b,t):
    return tuple(x+t*y for x,y in zip(a,b))
def d2(a,b):
    d=sub(a,b)
    return dot(d,d)
def clip(x):
    return min(Q(1),max(Q(0),x))
def nearest_point_to_segment(p,b0,b1):
    v=sub(b1,b0)
    assert dot(v,v)>0
    s=clip(dot(sub(p,b0),v)/dot(v,v))
    return d2(p,step(b0,v,s))
def between(a,b):
    p0,p1=a
    q0,q1=b
    u,v,w=sub(p1,p0),sub(q1,q0),sub(p0,q0)
    aa,bb,cc,d,e=dot(u,u),dot(u,v),dot(v,v),dot(u,w),dot(v,w)
    assert aa>0 and cc>0
    candidates=[nearest_point_to_segment(x,*b) for x in a]+[nearest_point_to_segment(x,*a) for x in b]
    det=aa*cc-bb*bb
    assert det>=0
    if det:
        t=(bb*e-cc*d)/det
        s=(aa*e-bb*d)/det
        if 0<t<1 and 0<s<1:
            candidates.append(d2(step(p0,u,t),step(q0,v,s)))
    return min(candidates)
def certify_minimum(a,b,expected):
    p0,p1=a
    q0,q1=b
    u,v=sub(p1,p0),sub(q1,q0)
    candidates=[]
    for k in (Q(0),Q(1)):
        p=step(p0,u,k)
        q=step(q0,v,k)
        candidates.append((k,clip(dot(sub(p,q0),v)/dot(v,v))))
        candidates.append((clip(dot(sub(q,p0),u)/dot(u,u)),k))
    w=sub(p0,q0)
    aa,bb,cc=dot(u,u),dot(u,v),dot(v,v)
    det=aa*cc-bb*bb
    if det:
        d,e=dot(u,w),dot(v,w)
        t,s=(bb*e-cc*d)/det,(aa*e-bb*d)/det
        if 0<t<1 and 0<s<1:candidates.append((t,s))
    facts=[]
    def inward(x,g):
        return (x==0 and g>=0) or (x==1 and g<=0) or (0<x<1 and g==0)
    for t,s in candidates:
        v0=sub(step(p0,u,t),step(q0,v,s))
        if inward(t,dot(u,v0)) and inward(s,-dot(v,v0)):
            assert dot(v0,v0)==expected
            facts.append([t in (0,1),s in (0,1)])
    assert facts
    return sorted({tuple(row) for row in facts})
def bracket(x):
    assert x>=0
    scale=10**24
    q=isqrt((x.numerator*scale**2)//x.denominator)
    assert Q(q,scale)**2<=x<Q(q+1,scale)**2
    return [q,q if Q(q,scale)**2==x else q+1]
def relation(value,x):
    if value is None:return None
    return (value**2>x)-(value**2<x)
old=Path(sys.argv[3])
expected=json.loads(old.read_text())
assert out==expected['rows'] and dict(counts)==expected['counts']
assert set(captures)=={(x['file'],i) for x in out if x['edge']==1249 and x['code']==3400 and 'degree' in x for i in [1512,1520]}
proof=[]
for h in sorted({h for h,_ in captures}):
    exact,exa_pts,exa_words=captures[h,1520]
    opposite,opp_pts,opp_words=captures[h,1512]
    assert exact==exa_pts[0]==exa_pts[1] and opposite==opp_pts[0] and opposite!=opp_pts[1]
    admitted=[r for r in out if r['file']==h and r['edge']==1249 and 'degree' in r]
    assert len(admitted)==2 and all(r['degree']==r['spans']==1 and not r['rational'] for r in admitted)
    gap=between(exact,opposite)
    assert gap>0 and between(opposite,exact)==between(exact[::-1],opposite[::-1])==gap
    terms=[]
    for fin,trace,xyz,rows in [(1520,exact,exa_pts,exa_words),(1512,opposite,opp_pts,opp_words)]:
        deviations=[d2(a,b) for a,b in zip(trace,xyz[1])]
        for n,i,k,off,word in rows:
            x=None if word in (None,'c2bc928f996e0000') else num(bytes.fromhex(word))
            assert x is None or x>=0
            terms.append([fin,n,i,k,off,word,'omitted' if word is None else 'null' if x is None else 'stored',
                          [relation(x,q) for q in [gap,*deviations]]])
    proof.append(dict(file=h,edge=1249,minimumBetweenTraces24=bracket(gap),minimumOptimalityWitness=certify_minimum(exact,opposite,gap),terms=terms,
        FIN1520OwnedEndpointGaps24=[bracket(d2(a,b)) for a,b in zip(exact,exa_pts[1])],
        FIN1512OwnedEndpointGaps24=[bracket(d2(a,b)) for a,b in zip(opposite,opp_pts[1])]))
print(json.dumps(dict(distanceUnitMetres='1e-24',candidates=proof),sort_keys=True,separators=(',',':')))
