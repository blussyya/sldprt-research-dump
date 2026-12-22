import sys
from pathlib import Path
exec((Path(sys.argv[1])/'EXP1552/check.py').read_text().split('def examine',1)[0])
r,=json.load(sys.stdin)
assert (r['code'],r['config'],r['edge'],r['basis'],r['depth'])==(8000,0,1627,1672,0)
assert r['topology']=='two distinct vertices' and sorted(x['type'] for x in r['fs'])==['B_SURFACE','TORUS']
s,=[f['signature'] for f in r['fs'] if f['type']=='TORUS']
O,A,X=map(vr,(s['p'],s['a'],s['x']))
R,m=F(s['M']),F(s['m'])
assert dot(A,A)==dot(X,X)==1 and not dot(A,X) and R>m>0
c=r['c']
assert c['degree']==2 and c['nc']==3 and c['dim']==4 and c['rat'] and not c['closed'] and not c['periodic'] and c['mult']==[3,3]
Q=[vr(c['xyz'][i:i+4]) for i in (0,4,8)]
assert all(q[3]>0 for q in Q)
points=[project(Q[0]),project(Q[-1])]
assert points[::1 if r['sense'] else -1]==list(map(vr,r['vr']))
W=[q[3] for q in Q]; WW=product(W,W)
D=[sub(q[:3],sc(O,q[3])) for q in Q]
q2=[sum(z) for z in zip(*(product(col,col) for col in zip(*D)))]
A0=add(q2,sc(WW,R*R-m*m)); H=[dot(z,A)for z in D]
bb=sub(product(A0,A0),sc(product(WW,sub(q2,product(H,H))),4*R*R))
assert all(x>0 for x in bb[:7]) and all(x<0 for x in bb[7:])
def ev(t):
    k=[(1-t)**2,2*t*(1-t),t*t]
    v=[dot(k,col) for col in zip(*D)]; w=dot(k,W)
    rad=dot(cross(v,A),cross(v,A))
    return (dot(v,v)+(R*R-m*m)*w*w)**2-4*R*R*w*w*rad
for i in range(9):
    t=F(i,8)
    assert ev(t)==sum(comb(8,k)*x*t**k*(1-t)**(8-k) for k,x in enumerate(bb))
a,b=F(0),F(1)
for _ in range(40):
    t=(a+b)/2; y=ev(t);assert y
    if y>0:a=t
    else:b=t
assert [str(a),str(b)]==['419452686051/549755813888','838905372103/1099511627776']
assert all(F(2)**-83<=abs(ev(t)/w**4)<F(2)**-82 for t,w in ((F(0),W[0]),(F(1),W[-1])))
print(json.dumps(dict(h=r['h'],config=0,code=8000,edge=1627,basis=1672,actualFINQuarticSigns=[1,-1] if r['sense'] else [-1,1],quarticAbsBinMetres4=[-83,-82],rootBracket=[str(a),str(b)],rootCount=1,peer=[{k:f[k] for k in ('face','fin','surface','type')} for f in r['fs']]),sort_keys=True))
