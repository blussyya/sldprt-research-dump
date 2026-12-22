import sys,json
from pathlib import Path
p=Path(sys.argv[1])/'EXP1802/check.py'
s=p.read_text().split('new=json.load(sys.stdin)',1)[0]
s=s.replace("    c=Counter(K)",'''    E=shape['edgeWord']; V=shape['vertexWords']
    def word(x):
        assert x[0]=='positive'
        return Q(__import__('struct').unpack('>d',bytes.fromhex(x[2]))[0])
    def distance(P,T): return sum((a-b)**2 for a,b in zip(P,T))
    gaps=[distance(P,T) for P,T in zip(vals,xyz[1])]
    shape['evaluatedEndpointVsEdge']=[(g>word(E)**2)-(g<word(E)**2) for g in gaps]
    shape['evaluatedEndpointVsVertex']=[(g>word(v)**2)-(g<word(v)**2) for g,v in zip(gaps,V)]
    shape['trimPointVsEdge']=[(g>word(E)**2)-(g<word(E)**2) for g in [distance(P,T) for P,T in zip(xyz[0],xyz[1])]]
    c=Counter(K)''')
exec(compile(s,str(p),'exec'))
data=json.load(sys.stdin); assert len(data)==2
for r in data:
 for f in r['sides']:
    x=f.pop('input',None)
    if x:
      x['edgeWord']=r['edgeWord'];x['vertexWords']=f['vertexWords']
      O,N,X=map(grab,x['plane'])
      V=[grab(z) for z in x['fin']]; T=[grab(z) for z in x['xyz']]
      def qword(z):return Q(__import__('struct').unpack('>d',bytes.fromhex(z[2]))[0])
      def cmp(a,b):return (a>b)-(a<b)
      def plane(P):
          j=dot(tuple(a-b for a,b in zip(P,O)),N)
          return j*j/dot(N,N)
      def dist(P,Q):return sum((a-b)**2 for a,b in zip(P,Q))
      f['storedXYZEqualsFIN']=[P==J for P,J in zip(T,V)]
      f['storedXYZEqualsReversedFIN']=[P==J for P,J in zip(T,V[::-1])]
      f['finPlaneVsEdge']=[cmp(plane(P),qword(r['edgeWord'])**2) for P in V]
      f['finPlaneVsVertex']=[cmp(plane(P),qword(j)**2) for P,j in zip(V,f['vertexWords'])]
      f['storedXYZPlaneExact']=[plane(P)==0 for P in T]
      f['finPlaneExact']=[plane(P)==0 for P in V]
      f['storedXYZDistanceVsEdge']=[cmp(dist(P,J),qword(r['edgeWord'])**2) for P,J in zip(T,V)]
      f['storedXYZDistanceVsVertex']=[cmp(dist(P,J),qword(j)**2) for P,J,j in zip(T,V,f['vertexWords'])]
      d,_,n,_=x['n']; K=[v for v,m in zip(grab(x['K']),x['M']) for _ in range(m)]
      a,b=[grab(v)[0] for v in x['p']]
      f['storedParmOrder']=cmp(a,b)
      f['storedParmsInLiteralDomain']=[K[d]<=v<=K[n] for v in (a,b)]
      f['periodicFlag']=x['flags'][0]
      why,out=phase(x)
      f['result']=out or {'withheld':why}
      for k in ('evaluatedEndpointVsEdge','evaluatedEndpointVsVertex','trimPointVsEdge'):
        if k in x:f[k]=x[k]
print(json.dumps(data,sort_keys=True))
