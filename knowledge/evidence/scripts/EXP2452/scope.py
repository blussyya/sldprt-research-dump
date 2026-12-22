from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1])
load=lambda p:json.load(lzma.open(p))
N=[r for r in load(S/'EXP1448/checked.json.xz')['rows'] if r['group']=='net']
assert len(N)==1000 and len({r['h'] for r in N})==1000
E=load(S/'EXP1697/proof.json.xz')
F=load(S/'EXP2311/proof.json.xz')
e=E['rows'][0]
f=next(q for q in F['rows'] if q[0]==e[0] and q[1:3]==e[1:3])
target=next(q for q in F['frames'] if q[:5]==f[:5])
assert e[-1]['ringSize']==2 and e[-1]['reason'] is None and f[-1]['sameBody']
C=dict(h=f[0],config=f[3+1],stream=target[6],expanded=target[5],
       nativeFrame=next(v for v in load(S/'EXP1670/scope.json.xz') if (v['h'],v['stream'],v['frame'])==tuple(f[:3])),
       curveMembers=[q[0]for q in e[-1]['chain']],surfaceMembers=f[-1]['faces'],
       checkedCurve=e[-1]['curve'],checkedSurface=f[-1]['id'],aliasSlots=E['counts']['accepted'],
       surfaceRings=F['counts']['head-returning ring'])
print(json.dumps(dict(net=[[r['h'],r['code'],r['sel']['selected']]for r in N],control=C),separators=(',',':')))
