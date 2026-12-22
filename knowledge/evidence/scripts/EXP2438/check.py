from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import base64
import re
import sys

S = Path(sys.argv[1]).resolve()
old = S / 'EXP2044/independent/check.py'
src = old.read_text().split('rows=[]; T=Counter()')
assert len(src) == 2
ns = {}
exec(compile(src[0], str(old), 'exec'), ns)
header, classes, names = (ns[k] for k in ('header', 'classes', 'candidates'))
read, tag = (ns[k] for k in ('read', 'pair_tag'))
rows = []
combined = Counter()
for line in sys.stdin:
    d = json.loads(line)
    assert d['i'] == 0 and d['c'] == 3400 and len(d['faces']) == d['faceCount']
    cfg, h = map(base64.b64decode,(d['config'],d['head']))
    end, logs = header(h)
    _, q, vals, _ = read(h,3400)
    assert end == q and logs=={(i,n):[[a,k,s] for a,k,_,_,s,_ in v] for i,n,v in vals}
    created = defaultdict(list)
    others = defaultdict(list)
    for (i,name), events in logs.items():
        for at,event,sec in events:
            (created if event==0 else others)[i,sec].append((at,name))
    bounds = classes(cfg)
    named = defaultdict(list)
    for a,z,i,n in names(cfg,tag(cfg)):
        x = bounds[a]
        y = logs.get((i,n),[])
        cr = [sec for _,kind,sec in y if kind==0]
        if len(x)!=1 or len(cr)!=1: continue
        named[i,cr[0]].append([x[0][0],x[0][1],z-4])
    counts = Counter()
    out = []
    for f,node,owner,attr,start,w,tail,u,car,carid,at,controls in d['faces']:
        assert owner is not None
        count=len(w)
        assert count in (5,6,7,12,13)
        assert len(u)==(2 if count<12 else 3)
        assert w[3]==0 and (count<12 or w[9]==0)
        parts = []
        ix = [1] if count<12 else [1,7]
        assert len(ix)==len(at)==len(controls)
        for j,pairAt,shifts in zip(ix,at,controls):
            pair=(w[j],w[j+1]&0xffffffff)
            assert pairAt==start+4*j and len(shifts)==4
            choices=created[pair]
            assert len(choices)==1
            if pair in others: assert not others[pair]
            offset,_=choices[0]
            literal=named.get(pair,[])
            assert len(literal)<=1
            counts['samePairShifted']+=sum(tuple(t)==pair for t in shifts)
            counts['anyCreatedPairShifted']+=sum(bool(created.get(tuple(t))) for t in shifts)
            counts['otherCreatedSameSecond']+=len({i for i,sec in created if sec==pair[1] and i!=pair[0]})>0
            counts['nonCreateMatches']+=len(others.get(pair,[]))
            role='outer' if j==1 else 'inner'
            counts['positive:'+role]+=1
            counts['literalSource:'+role]+=bool(literal)
            counts['sameIndexOrNodeID:'+role]+=pair[0] in (f,node,car,carid)
            parts.append([role,pairAt,pairAt+8,offset,literal])
        if count==5:
            counts['priorFiveWord']+=1
        else:
            counts['longer:'+str(count)]+=1
            counts['newPairs']+=len(parts)
            out.append([attr,f,owner,start,tail,count,len(u),parts])
    combined.update(counts)
    rows.append({'h':d['h'],'configuration':d['i'],'fieldComparisons':counts,'longerSources':out,
                 'ordinaryPartitionSha256':d['sd'],'expandedSha256':d['ns']})
assert len(rows)==10 and combined['priorFiveWord']==283
assert combined['newPairs']==88 and combined['positive:inner']==5
print(json.dumps({'combined':combined,'parts':sorted(rows,key=lambda r:r['h'])},sort_keys=True,separators=(',',':')))
