from pathlib import Path
from hashlib import sha256
from collections import Counter, defaultdict
import json,lzma,sys
p=Path(sys.argv[1]); d=Path(sys.argv[2])
assert sha256((p/"EXP1689/proof.json.xz").read_bytes()).hexdigest()=="c2d7e992c80b1d157df6022f702690d35613cf93cb757d2735b5b2a4687443cc"
assert sha256((p/"EXP1774/proof.json").read_bytes()).hexdigest()=="7c10f01a4048cc356b10d1bfae2d28d35c0574f147749f13518eb70ebf6e3cf9"
manifest=json.loads(lzma.decompress((p/'EXP1689/proof.json.xz').read_bytes()))
ex=(1689,1709,1715,1721,1744,1745,1751,1852)
base=json.loads((p/'EXP1774/proof.json').read_text())
paths={1689:p/'EXP1689/overlay.json',1751:p/'EXP1751/delta.json',1852:p/'EXP1852/delta.json'}
digest={int(n):h for n,h in base['priorDigests'].items()}
digest[1852]=next(h for h,f in (line.split() for line in (p/'EXP1852/SHA256SUMS').read_text().splitlines()) if f=='delta.json')
signals=defaultdict(set)
for n in ex:
    raw=paths.get(n,d/f'{n}.json').read_bytes()
    assert sha256(raw).hexdigest()==digest[n]
    for h,s,f,spans in json.loads(raw):
        for a,b,label,e,before in spans:
            if label.startswith('intersectionData.'):
                assert e==n and before=='plain' and b>a and (b-a)%8==0
                for position in range(a,b,8): signals[h[:8],s,f,position].add(n)
before={tuple(r[:4]) for r in base['records']}
counts=Counter(); rows=[]
for f in manifest['frames']:
    k=(f['h'][:8],f['stream'],f['frame'])
    for r in f['records']:
        if r['uvType']!=4 or r['extraTupleCount']:continue
        a,b=r['dataRange']; m=r['sampleCount']; assert b-a==32*m
        ident=(*k,r['curve'])
        w=[[] for _ in range(4)]
        for j in range(m):
            for col in range(4):
                if sig:=signals.get((*k,a+32*j+8*col)):
                    w[col].append([j,sorted(sig)])
        joint=[j for j in range(m) if all(any(k==j for k,_ in t) for t in w)]
        if ident in before:
            assert joint
            continue
        for c,t in enumerate(w):
            if t:counts[f'column{c}']+=1
        counts['coverage'+''.join(str(i) for i,x in enumerate(w) if x)]+=1
        counts['allColumns']+=all(w)
        counts['jointRows']+=len(joint)
        counts['records']+=1
        if all(w):continue
        slots=[]
        for slot in (0,1):
            u,v=w[2*slot:2*slot+2]
            if u and v:
                if {n for n,_ in u}&{n for n,_ in v}:counts['existing joint slot']+=1
                else: slots.append(slot)
        if slots:
            counts['lateral slots']+=len(slots)
            rows.append([*ident,r['chart'],r['data'],r['surfaceOrder'],a,b,w,f['streamDigest'],f['expandedDigest'],slots])
assert counts['records']==270 and len(before)==68
print(json.dumps({'digests':digest,'counts':counts,'lateral':rows},sort_keys=True,separators=(',',':')))
