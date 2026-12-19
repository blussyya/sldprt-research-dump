"""Test the density factor stored eight bytes before the centroid."""
from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path

root,maps,S,candidates,verified=map(Path,sys.argv[1:])
S=S.resolve()
sys.path.insert(0,str(S/'EXP183'))
from arrays import inputs

V={(r['file'],r['config'],r['at']):r for r in json.load(verified.open())}
W=defaultdict(list)
for r in json.load(candidates.open())['rows']:
    q=V.get((r['file'],r['config'],r['at']))
    if q and 'massPerVolume'in q and q['centroidResidual']<=1e-9 and q['volumeRelative']<=1e-9 and q['areaRelative']<=1e-9:
        W[r['file']].append(r)
R=[]
for f in inputs(root,maps):
    for r in W.pop(f['sha'],()):
        stream=next(s for s in f['streams']if s['id']==r['stream'])
        b=stream['data'];a=r['at']
        q=V[f['sha'],r['config'],a]
        coords=[a-8,a-4,a-12,a-16,a-6,a-10]
        factors=[struct.unpack_from('<d',b,p)[0]for p in coords]
        rho=q['massPerVolume']
        R.append(dict(file=r['file'],stream=r['stream'],config=r['config'],code=r['code'],
                      slotAt=a,expected=rho,factorAt=a-8,word=factors[0],
                      matched=[math.isfinite(x)and abs(x-rho)<=abs(rho)*1e-9 for x in factors]))
assert not W
print(json.dumps(R,indent=1))
