"""Keep both copies only where a guarded native whole-body box agrees by bits."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

S=Path(sys.argv[1])
sc=json.load(open(sys.argv[2]))
P=json.load(open(sys.argv[3]))['rows']
N={(r['h'],r['i'],r['a']):r for r in json.load(open(sys.argv[4]))}
g=next(x for x in sc if (x['pre'],x['post'])==('copiedNamingLink.savedSecond','parameterRelease.savedRelease'))
bounds={(h,i,a,z) for h,i,c,a,z in g['rows']}
def exact(native):
    return [[q['index'],q['step'],*m[2:5]] for q in native.get('states',[]) for m in q['matches']
            if m[0]=='wholeBody' and m[1]=='boundedAnalyticEdges' and m[-1]]
rows=[]; proposed=[]; totals=Counter(gaps=g['count'],bytes=g['bytes'])
for r in P:
    h,i,a,z=[r[k] for k in ('h','i','a','z')]
    assert (h,i,a,z) in bounds
    assert len(r['candidates'])==1
    x,y,p,q,e0,e1,n0,n1,shift,_=r['candidates'][0]
    assert a<=x<x+32<=y<y+32<=z and not shift
    b=N.pop((h,i,a))
    assert b['scope']==r['scope']
    states=exact(b)
    floats=[m for q in b.get('states',[]) for m in q['matches']]
    shifts=sum(len(q['shifted']) for q in b.get('states',[]))
    totals['paired']+=1
    totals['nativeAny']+=bool(floats)
    totals['exactWholeAnalytic']+=bool(states)
    totals['shiftedNative']+=shifts
    if states:
        assert not shifts
        for at in (x,y):
            proposed.append([h,i,at,at+24,'releaseBox.checkedCentreMetresLE64'])
            proposed.append([h,i,at+24,at+32,'releaseBox.checkedDiagonalMetresLE64'])
    rows.append([h,i,r['c'],r['scope'],a,z,x,y,n0,n1,shift,shifts,len(floats),states])
assert not N
R=defaultdict(set)
for q in json.load(lzma.open(S/'EXP1220/net-release-prefixes.json.xz'))['rows']:
    R[q['file'],q['stream']].add(q['a'])
net=json.loads(lzma.decompress(b''.join(f.read_bytes() for f in sorted((S/'EXP1570').glob('net-pairs.part*.xz')))))['rows']
native={(r['h'],r['i'],r['a']):r for r in json.load(lzma.open(S/'EXP1570/net-native.json.xz'))}
tot2=Counter(); held=[]
for r in net:
    k=(r['h'],r['i'],r['a'])
    [x,y,*_]=r['candidates'][0]
    following=[d for d in (169,173) if y+32+d in R[r['h'][:8],r['i']]]
    if not following:continue
    assert len(following)==1
    tot2['pairedRelease']+=1
    if k not in native:continue
    tot2['nativeCompared']+=1
    n=native[k]
    assert n['scope']==r['scope']
    v=exact(n)
    if v:
        assert all(not q['shifted'] for q in n['states'])
        tot2['exactWholeAnalytic']+=1
        held.append([r['h'],r['i'],r['c'],r['scope'],x,y,y+32+following[0],v])
assert all(a<=z for _,_,a,z,_ in proposed)
out=sorted(proposed)
assert all(x[:2]!=y[:2] or x[3]<=y[2] for x,y in zip(out,out[1:]))
print(json.dumps(dict(original=totals,net=tot2,witnesses=sorted(rows),netExact=sorted(held),proposed=out),
                 sort_keys=True,separators=(',',':')))
