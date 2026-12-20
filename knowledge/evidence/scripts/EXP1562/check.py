"""Compare measured source discrepancies separately against stored native words."""
from collections import Counter
from fractions import Fraction as F
from math import isqrt
import json
import lzma
import struct
import sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=int(sys.argv[3])

def v(a):return list(map(F,a))
def val(h):return F(struct.unpack('<d',bytes.fromhex(h))[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def dis2(a,b):z=sub(a,b);return dot(z,z)
def ivr(x):return iv.mpf(x.numerator)/x.denominator
def vI(a):return list(map(ivr,a))
def sqnorm(a):return sum(x**2 for x in a)
def norm(a):return iv.sqrt(sqnorm(a))
def sign(a):return (a>0)-(a<0)
def bounds(x,scale=10**21):
 a,b=(F(*to_rational(z))*scale for z in x._mpi_)
 return [max(0,a.numerator//a.denominator),-((-b.numerator)//b.denominator)]
def exact_root(x,scale=10**21):
 q=x*scale*scale
 a=isqrt(q.numerator//q.denominator)
 return [a,a if a*a==q else a+1]
def roles(t,k,name):
 o={'edge':t['edge'],'ownerFace':t['face'],'oppositeFace':t['oppositeFace'],'bodyResLinear':t['body']}
 if not name.startswith('wrapper POINT'):o['vertex']=t['vertex'][k]
 return o;
def classify_exact(s,m):
 if m['state']!='positive':return m['state']
 return {-1:'below',0:'equal',1:'above'}[sign(s-val(m['le'])**2)]
def classify_iv(d,m):
 if m['state']!='positive':return m['state']
 w=val(m['le'])
 a,b=map(lambda z:F(*to_rational(z)),d._mpi_)
 return 'below' if b<w else 'above' if a>w else 'equal' if a==b==w else 'overlap refused'
def record_exact(name,k,d,t):
 return {'question':name,'vertexOrdinal':k,'squaredMetres':[d.numerator,d.denominator],
         'distanceZm':exact_root(d),'wordComparisons':{x:classify_exact(d,w) for x,w in roles(t,k,name).items()}}
def record_iv(name,k,d,t):
 return {'question':name,'vertexOrdinal':k,'distanceZm':bounds(d),
         'wordComparisons':{x:classify_iv(d,w) for x,w in roles(t,k,name).items()}}
def classify_linear_pair(w,h,z):
 # Compare (w - h/sqrt(z)) with zero, exactly.
 if sign(w)!=sign(h):return sign(w-h)
 return sign(w)*sign(w*w*z-h*h)
def record_line_param(name,k,P,O,D,u,t):
 v=sub(P,O);q=dot(D,D)
 w=dot(v,v)+u*u;h=2*u*dot(v,D)
 d=vI(v);dv=vI(D);tm=ivr(u);n=norm(dv)
 diff=iv.sqrt(sqnorm([x-tm*y/n for x,y in zip(d,dv)]))
 ls=record_iv(name,k,diff,t)
 ls['wordComparisons']={x:({-1:'below',0:'equal',1:'above'}[classify_linear_pair(w-val(y['le'])**2,h,q)] if y['state']=='positive' else y['state'])
                        for x,y in roles(t,k,name).items()}
 return ls
Q=json.load(sys.stdin)
with lzma.open(sys.argv[1],'rt') as f:
 bins={(r['loop'],r['edge']):r['status']for r in json.load(f)['rows']}
with lzma.open(sys.argv[2],'rt') as f:
 bs={r['edge']:r for r in json.load(f) if r['h']==Q['h'] and r.get('interval')=='explicit stored trim'}

out=[]
for L in Q['loops']:
 for p in L['rows']:
    kind=p['kind'];T=p['tolerance']
    r={k:p[k]for k in ('edge','type','kind','fin','other','peer','verts')}
    r.update(loop=L['loop'],tolerance=T,measurements=[])
    points=[v(x)if x is not None else None for x in p['points']]
    if kind=='LINE':
        C,D=map(v,[p['line']['p'],p['line']['d']]);n=dot(D,D);assert n>0
        distances=[dot(w,w)/n for X in points for w in [cross(sub(X,C),D)]]
        r['binDisposition']=bins.pop((L['loop'],p['edge']))
        r['measurements'] += [record_exact('actual vertex to unbounded LINE',i,x,T)for i,x in enumerate(distances)]
    if 'trim' in p:
        assert p['sense']=='+'
        WP=list(map(v,p['trimPoints']))
        r['measurements'] += [record_exact('actual vertex to wrapper POINT',i,dis2(x,w),T) for i,(x,w) in enumerate(zip(points,WP))]
        if kind=='LINE':
            r['measurements'] += [record_line_param('actual vertex to LINE at wrapper parameter',i,x,C,D,u,T)
                                  for i,(x,u)in enumerate(zip(points,v(p['trim'])))]
            r['measurements'] += [record_line_param('wrapper POINT to LINE at wrapper parameter',i,w,C,D,u,T)
                                  for i,(w,u)in enumerate(zip(WP,v(p['trim'])))]
        elif kind=='B_CURVE':
            q=bs[p['edge']]
            assert p['curve']==q['basis']
            r['measurements'] += [record_exact(label,i,F(*x),T)
                 for z,label in [('edgeVertexDistanceSquared','actual vertex to B_CURVE at wrapper parameter'),
                                 ('wrapperPointDistanceSquared','wrapper POINT to B_CURVE at wrapper parameter')]
                 for i,x in enumerate(q[z])]
        elif kind=='CIRCLE':
            C,N,X=map(v,[p['circle']['p'],p['circle']['n'],p['circle']['x']])
            R=F(p['circle']['r'])
            assert R>0 and any(N) and any(X) and dot(N,X)==0
            n,x,c=vI(N),vI(X),vI(C);nn=norm(n);xx=norm(x);r0=ivr(R)
            g=[a/nn for a in n];b=[a/xx for a in x];u=cross(g,b)
            for i,(P,W,t) in enumerate(zip(points,WP,v(p['trim']))):
                z=vI(sub(P,C));a=dot(z,g);d=norm([y-a*b0 for y,b0 in zip(z,g)])
                r['measurements'].append(record_iv('actual vertex to unbounded CIRCLE',i,iv.sqrt(a**2+(d-r0)**2),T))
                th=ivr(t)
                target=[x+r0*(iv.cos(th)*y+iv.sin(th)*z)for x,y,z in zip(c,b,u)]
                r['measurements'].append(record_iv('actual vertex to CIRCLE at wrapper parameter',i,norm(sub(vI(P),target)),T))
                r['measurements'].append(record_iv('wrapper POINT to CIRCLE at wrapper parameter',i,norm(sub(vI(W),target)),T))
    out.append(r)
assert not bins and len(out)==145
print(json.dumps({k:Q[k]for k in ('h','config','face','body','surface')}|{'rows':out},sort_keys=True,separators=(',',':')))

