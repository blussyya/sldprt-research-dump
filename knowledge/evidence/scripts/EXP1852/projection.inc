def dot(a,b):return sum(x*y for x,y in zip(a,b))
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))

def projection(s):
    axes,control=s
    p,n,k,_,_=axes[1]
    assert p==1 and n==2 and k[0]==k[1]<k[2]==k[3]
    lo,hi=k[1:3]
    assert len(control)%2==0
    pairs=list(zip(control[::2],control[1::2]))
    assert all(a[3]==b[3] for a,b in pairs)
    points=[tuple(x/a[3] for x in a[:3]) for a,b in pairs]
    delta=[tuple((y-x)/a[3] for x,y in zip(a[:3],b[:3])) for a,b in pairs]
    d=delta[0]
    assert any(d) and all(x==d for x in delta)
    a=points[0]
    v=[minus(p,a) for p in points[1:]]
    parallel=all(dot(x,d)==0 for x in v)
    if parallel:return ('parallel',a,d,d,lo,hi)
    # An independent covector can still annihilate every base-control difference.
    b=next((q for q in v if any(q)),None)
    assert b is not None
    c=next((cross(b,q) for q in v if any(cross(b,q))),None)
    if c is None:
        c=minus(tuple(dot(b,b)*x for x in d),tuple(dot(d,b)*x for x in b))
    if not dot(c,d) or any(dot(q,c) for q in v):return None
    return ('oblique',a,d,c,lo,hi)

result=[]
