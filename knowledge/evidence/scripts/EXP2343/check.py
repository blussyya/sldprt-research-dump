from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

S,D=map(Path,sys.argv[1:3])
def raw(x):
    a=bytes.fromhex(x[2])
    assert len(a)==x[1]-x[0]
    return a

outside={tuple(x[:5]):x for x in json.loads((D/'proof.json').read_bytes())['rows']}
inside={tuple(x[:5]):x for x in json.loads((S/'EXP2278/plane-final.json').read_bytes())['rows']}
O=json.loads(sys.stdin.read())
counts=Counter();results=[]
for f in O:
    pref=tuple(f[k] for k in ('h','stream','frame'))
    limit_index=defaultdict(list)
    for r in f.get('rows',[]):
        for j,(i,t,w) in enumerate(r['limits']):
            if t=='L':
                p=raw(w)
                assert len(p)==24
                limit_index[p].append((r['curve'],i,j))
    for r in f.get('rows',[]):
        k=(*pref,r['curve'])
        intervals=[(j,i,raw(w)) for j,(i,t,w) in enumerate(r['limits']) if t=='L']
        X=raw(r['xyz'])
        assert len(X)==24*r['count']
        related=[]
        for i in range(r['count']):
            tag=(*k,i)
            if tag in outside: mode='outside'; ref=outside.pop(tag)
            elif tag in inside: mode='inside'; ref=inside.pop(tag)
            else: continue
            first=i==0; last=i==r['count']-1
            here=X[24*i:24*i+24]
            exact=[(j,q) for j,q,p in intervals if p==here]
            term=any((j==0 and first) or (j==1 and last) for j,_ in exact)
            flipped=any((j==0 and last) or (j==1 and first) for j,_ in exact)
            other=sum(q!=r['curve'] for q,_,_ in limit_index.get(here,[]))
            counts[(mode,'rows')]+=1
            counts[(mode,'firstOrLast')]+=first or last
            counts[(mode,'sameTerminalLimit')]+=term
            counts[(mode,'oppositeTerminalLimit')]+=flipped
            counts[(mode,'anyOwnLimit')]+=bool(exact)
            counts[(mode,'anyWrongIntersectionLimit')]+=bool(other)
            if mode=='inside':
                assert {q for _,q in exact}==set(ref[-1])
                continue
            assert ref[5]==r['data'][0]+32*i+16
            shifted=[]
            for dx in (-8,-4,-2,2,4,8):
                a=24*i+dx
                if 0<=a<=len(X)-24:
                    shifted.append([dx,any(p==X[a:a+24] for _,_,p in intervals)])
            adjacent=[]
            for j in (i-1,i+1):
                if 0<=j<r['count']:
                    adjacent.append([j,any(p==X[24*j:24*j+24] for _,_,p in intervals)])
            results.append([*tag,first,last,exact,term,flipped,other,shifted,adjacent])
assert not outside and not inside and len(results)==64
print(json.dumps(dict(rows=sorted(results),counts=[[*k,v] for k,v in sorted(counts.items())]),sort_keys=True,separators=(',',':')))
