# Closed cells include ties and both signs at zero, a conservative superset.
def cell(b):
    y=struct.unpack('>d',b)[0]
    assert isfinite(y)
    a,z=nextafter(y,-inf),nextafter(y,inf)
    assert isfinite(a) and isfinite(z)
    x=Q(y)
    return ((Q(a)+x)/2,(Q(z)+x)/2)

def add(a,b):return a[0]+b[0],a[1]+b[1]
def sub(a,b):return a[0]-b[1],a[1]-b[0]
def mul(a,b):
    t=[a[i]*b[j] for i in range(2) for j in range(2)]
    return min(t),max(t)

@cache
def cells(a,b):
    p,n,k,o,e=a
    l,h=cell(b)
    l=max(l,k[p],o[0],e[0]); h=min(h,k[n],o[1],e[1])
    if l>h:return None
    return [(i,(max(l,k[i]),min(h,k[i+1]))) for i in range(p,n)
            if k[i]<k[i+1] and l<=k[i+1] and k[i]<=h]

def blend(a,i,x,r):
    p,_,k,_,_=a
    d=list(r)
    for z in range(1,p+1):
        for j in range(p,z-1,-1):
            h=i-p+j
            low=k[h]; den=k[i+1+j-z]-low
            t=((x[0]-low)/den,(x[1]-low)/den)
            assert 0<=t[0]<=t[1]<=1
            d[j]=tuple(add(l,mul(t,sub(r,l))) for l,r in zip(d[j-1],d[j]))
    return d[p]

def enclosure(s,ub,vb):
    a,b=s[0]; poles=s[1]
    us,vs=cells(a,ub),cells(b,vb)
    if not us or not vs:return None
    p,q=a[0],b[0]; nv=b[1]
    result=[]
    for i,u in us:
        for j,v in vs:
            net=[poles[ii*nv+j-q:ii*nv+j+1] for ii in range(i-p,i+1)]
            columns=[blend(b,j,v,[tuple((x,x) for x in point) for point in col]) for col in net]
            bounds=blend(a,i,u,columns)
            # Nonnegative partition of unity bounds the denominator independently.
            w=max(bounds[3][0],min(point[3] for col in net for point in col)),min(bounds[3][1],max(point[3] for col in net for point in col))
            assert 0<w[0]<=w[1]
            result.append([mul(x,(1/w[1],1/w[0])) for x in bounds[:3]])
    return result

def compare(boxes,raw):
    if boxes is None:return 'refused'
    targets=list(map(cell,raw))
    return 'excluded' if all(any(a[1]<b[0] or b[1]<a[0] for a,b in zip(box,targets)) for box in boxes) else 'overlap'

cell_rows=[]
