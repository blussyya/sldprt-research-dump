from fractions import Fraction as F
from math import nextafter,inf

def cells(x):
    return (F(nextafter(x,-inf))+F(x))/2,(F(nextafter(x,inf))+F(x))/2

def dot_box(p,o,n):
    lo=hi=F(0)
    for x,y,z in zip(p,o,n):
        a,b=cells(x);c,d=cells(y);e,f=cells(z)
        products=[r*s for r in (a-d,b-c) for s in (e,f)]
        lo+=min(products);hi+=max(products)
    return lo,hi

o=(1.,2.,1.);n=(0.,0.,1.)
z=nextafter(1.,inf);z2=nextafter(z,inf)
a,b,c=(dot_box((1.,1.,t),o,n) for t in (1.,z,z2))
assert a[0]<=0<=a[1] and b[0]<=0<=b[1] and c[0]>0
q=c[0]**2/sum(max(x*x,y*y) for x,y in map(cells,n))
assert F(2)**-106<=q<F(2)**-104
print('literal exact; literal mismatch overlaps; strict exclusion lower bound 2^-53 m')
