from math import nextafter, inf
from struct import unpack

def ci(x):
    return (Q(x),Q(x))
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def minus(a,b):return (a[0]-b[1],a[1]-b[0])
def times(a,b):
    v=[x*y for x in a for y in b]
    return min(v),max(v)
def div(a,b):
    assert b[0]>0
    return times(a,(1/b[1],1/b[0]))
def cell(bit):
    (x,)=unpack('>d',bit)
    q=Q(x)
    a,z=Q(nextafter(x,-inf)),Q(nextafter(x,inf))
    return (a+q)/2,(q+z)/2
def cells(width):
    b=bytes.fromhex(width[2]);assert len(b)%8==0
    return [cell(b[i:i+8]) for i in range(0,len(b),8)]
def box_radius2(box,point):
    assert all(a<=p<=b for (a,b),p in zip(box,point))
    return sum(max(abs(a-p),abs(b-p))**2 for (a,b),p in zip(box,point))
def rounding(shape,vals):
    assert shape['flags']==[False,False] and shape['n']==[1,2,2,2] and shape['M']==[2,2]
    L,R=cells(shape['K']); den=minus(R,L); assert den[0]>0
    O,A,X=map(cells,shape['plane'])
    Y=[minus(times(A[(j+1)%3],X[(j+2)%3]),times(A[(j+2)%3],X[(j+1)%3])) for j in range(3)]
    C=cells(shape['C'])
    result=[]
    min_inside=[]
    for w,nominal in zip(shape['p'],vals):
        t,=cells(w)
        alpha=div(minus(t,L),den)
        min_inside.append(alpha[0]>=0 and alpha[1]<=1)
        uv=[add(C[j],times(alpha,minus(C[j+2],C[j]))) for j in range(2)]
        box=[add(o,add(times(uv[0],x),times(uv[1],y))) for o,x,y in zip(O,X,Y)]
        result.append(box_radius2(box,nominal))
    return result,min_inside
