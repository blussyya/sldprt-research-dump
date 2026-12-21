from fractions import Fraction as F
from pathlib import Path
import json,sys

source=Path(sys.argv[1]).read_text()
exec(source[source.index('def noempty'):source.index('def audit')])
old=json.loads(Path(sys.argv[2]).read_text())
p=json.load(sys.stdin)
def mul(a,b):
    r=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):r[i+j]+=x*y
    return noempty(r)
def interpolate(nodes,ys):
    r=[F(0)]*len(nodes)
    for i,t in enumerate(nodes):
        k=[F(1)]
        for j,u in enumerate(nodes):
            if i!=j:k=mul(k,[-u/(t-u),1/(t-u)])
        for j,w in enumerate(k):r[j]+=w*ys[i]
    return noempty(r)
nodes=[F(0),F(1,3),F(2,3),F(1)]
def add(a,b):
    out=[F(0)]*max(len(a),len(b))
    for i,x in enumerate(a):out[i]+=x
    for i,x in enumerate(b):out[i]+=x
    return noempty(out)
def poly_cox(k,K):
    a,b=K[k:k+2]
    v=[[F(1)] if i==k else [] for i in range(len(K)-1)]
    for d in range(1,4):
        w=[]
        for i in range(len(v)-1):
            e, f=K[i+d]-K[i],K[i+d+1]-K[i+1]
            q=mul(v[i],[(a-K[i])/e,(b-a)/e]) if e and v[i] else []
            r=mul(v[i+1],[(K[i+d+1]-a)/f,(a-b)/f]) if f and v[i+1] else []
            w.append(add(q,r))
        v=w
    return v
def bezier_poly(k,K,C):
    a,b=K[k:k+2]
    def evalcoord(t):
        w=local_cox(K,3,k,a+(b-a)*t)
        return [sum(x*y for x,y in zip(w,c)) for c in zip(*C)]
    f=[interpolate(nodes,v) for v in zip(*map(evalcoord,nodes))]
    v=poly_cox(k,K)
    def accum(rows):
        out=[]
        for r in rows:out=add(out,r)
        return out
    assert accum(v)==[1]
    assert f==[accum([[t*y for t in w] for w,y in zip(v,c)]) for c in zip(*C)]
    for u in [F(1,5),F(1,2),F(4,5)]:
        assert [val(v,u) for v in f]==evalcoord(u)
    return f
cases=[]
for e in p['rows']:
    for r in e['side']:
        x=r.pop('scratch')
        if x is None:continue
        assert r['clamped'] and r['sweepParallel'] and r['degree']==3 and not r['periodic'] and not r['rational']
        K=list(map(F,x['knots']))
        C=[list(map(F,v)) for v in x['projected']]
        assert len(K)==len(C)+4
        cells=[]
        for k in range(3,len(C)):
            if K[k]==K[k+1]:continue
            f=bezier_poly(k,K,C)
            g=[]
            for c in f:g=gcd(g,c)
            n=counts(g)
            if cells:assert cells[-1]['roots']['right']==n['left']
            cells.append({'k':k,'degrees':[len(c)-1 for c in f],'gcdDegree':len(g)-1,'roots':n})
        cases.append({'edge':e['edge'],'face':r['face'],'surface':r['surface'],'section':r['section'],'cells':cells})
assert p==old
assert len(cases)==4
assert all(len(r['cells'])==4 and all(c['gcdDegree']==0 for c in r['cells']) for r in cases)
assert counts(gcd([F(-1,2),F(1)],[F(1,4),F(-1),F(1)]))=={'all':False,'left':False,'right':False,'inside':1}
assert counts(gcd([F(-1,2),F(1)],[F(-1,3),F(1)]))['inside']==0
json.dump(dict(h=p['h'],expanded=p['expanded'],config=p['config'],cases=cases),sys.stdout,separators=(',',':'));print()
