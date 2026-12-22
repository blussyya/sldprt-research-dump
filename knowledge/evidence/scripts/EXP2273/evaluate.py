import json,sys
from collections import Counter
from pathlib import Path

S=Path(sys.argv[1]);p=S/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'),globals())
p=S/'EXP2268/check.py'
t=p.read_text()
t=t[t.index('NULL='):t.index('for e in json.load(sys.stdin):')]
exec(compile(t,str(p),'exec'),globals())

def evaluate_source(x,padded):
    raw=x['input']
    C={k:v for k,v in x.items() if k!='input'}
    g=raw['grid']
    fail,_=shape(g)
    Z=[logical_axis(a) for a in g['axis']]
    if any(a is None for a,m in Z):
        C['status']='surface logical array guard';return C
    assert [axis for axis,(_,m) in zip('uv',Z) if m['tailIndices']]==padded
    if fail!='declaredKnotLayout':
        C['status']='different raw evaluator guard';return C
    g0=dict(g,axis=[a for a,_ in Z])
    error,G=shape(g0)
    if G is None:
        C['status']=error;return C
    s=raw['uv']
    if s['periodic'] or s['rational'] or s['d']!=1:
        C['status']='pcurve not nonperiodic affine';
        return C
    try:V,UV=curve(s)
    except (AssertionError,TypeError,ValueError,IndexError):
        C['status']='pcurve literal layout refused';return C
    tt=[F(t)[0] for t in raw['par']]
    if any(x is None for x in tt) or not(V[3][0]<=min(tt)<max(tt)<=V[3][1]):
        C['status']='saved parameter interval refused';return C
    lo,hi=sorted(tt)
    breaks=sorted({lo,hi,*(t for t in V[2] if lo<t<hi)})
    uv=[UV(t) for t in breaks]
    # The UV curve is affine on each piece; endpoints bound each coordinate.
    if not all(q is not None for q in uv) or not all(
        max(K[d],O[0],E[0])<=v<=min(K[n],O[1],E[1])
        for q in uv for v,(d,n,K,O,E) in zip(q,G[0])):
        C['status']='occupied UV piece outside saved or canonical surface domain';return C
    a=[UV(t) for t in tt];E=[eval_grid(G,*x) for x in a]
    assert all(r is not None and r==eval_grid(G,*x,alternate=True)==direct(G,*x) for x,r in zip(a,E))
    T=[F(t) for t in raw['trim']]
    P=[F(p) for p in raw['fin']]
    C.update(status='exact endpoint comparison',affinePieces=len(breaks)-1,
             savedTrimExact=[a==b for a,b in zip(E,T)],
             unchangedFinExact=[a==b for a,b in zip(E,P)],
             reversedTrimExact=[a==b for a,b in zip(E,T[::-1])],
             transposedGridExact=[eval_grid(G,*p,layout='alternate')==t for p,t in zip(a,T)])
    return C

rows=json.load(sys.stdin)
for r in rows:
    r['candidates']=[evaluate_source(x,r['padded']) for x in r['candidates']]
C=Counter()
for r in rows:
    C.update(r['counts'])
    for x in r['candidates']:C[x['status']]+=1
print(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda r:(r['h'],r['surface']))),sort_keys=True,separators=(',',':')))
