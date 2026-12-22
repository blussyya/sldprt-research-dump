NULL=bytes.fromhex('c2bc928f996e0000')
counts=Counter(); R=[]
def logical_axis(a):
    raw=bits(a['knots']); m=a['mults']; k=a['nKnots']; n=a['nVerts']; d=a['degree']
    if (a['periodic'] or not 0<d<n or len(raw)!=len(m) or k>len(raw) or
       any(num(w) is None for w in raw[:k]) or any(not 0<x<=d+1 for x in m[:k]) or
       any(w!=NULL or x for w,x in zip(raw[k:],m[k:])) or sum(m[:k])!=n+d+1):
        return None,None
    p=a['knots'][0]
    f=dict(a,mults=m[:k],knots=[p,p+8*k,b''.join(raw[:k]).hex()])
    return f,dict(degree=d,controls=n,declaredDistinct=k,physicalPairs=len(raw),
       tailIndices=list(range(k,len(raw))),tailMultiplicity=m[k:],expanded=sum(m[:k]))
def perturb(a,case):
    raw=bits(a['knots']); m=a['mults']; k=a['nKnots']; p=a['knots'][0]
    if not len(raw)>k:return a
    if case=='shiftedKnots':
        raw=raw[1:]+raw[:1]
    elif case=='shiftedMultiplicities':
        m=m[1:]+m[:1]
    elif case=='wrongDistinctCount':
        k+=1
    else:raise AssertionError(case)
    return dict(a,nKnots=k,knots=[p,p+8*len(raw),b''.join(raw).hex()],mults=m)
