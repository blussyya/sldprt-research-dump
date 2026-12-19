"""Check one preset against all full-cylinder sector counts in the test scope."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,949,1176)]
from arrays import inputs
from read_reference_plane_box import TAG, TOL, check
from test_shoulder_count_presets import count

def main(root,maps,source,grids):
    W=defaultdict(list)
    Q={(a['h'],a['i'],a['at'],a['face'],a['later']):a
       for a in json.load(source.open())}
    for row in json.load(grids.open())['rows']:
        W[row['h']].append(row)
    tallies=Counter()
    best=defaultdict(Counter)
    by=defaultdict(set)
    proof=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]
        group=W.pop(h,[])
        if not group:continue
        names={q['id']:q['name'] for q in f['streams']}
        B={}
        for s in f['streams']:
            if s['type']!='Config-N':continue
            b=s['data']
            choices=set()
            for m in re.finditer(re.escape(TAG),b):
                a=m.end()
                r=check(b,a)
                if r is not None and r[0]>0 and max(r[1:3])<=TOL:
                    word=struct.unpack_from('<I',b,a+16)[0]
                    choices.add((r[0],word,s['id'],a))
            if len(choices)==1:B[s['name']]=next(iter(choices))
        for q in group:
            dim=B.get(names[q['i']].removesuffix('-ResolvedFeatures'))
            if dim is None:
                tallies['noSourceBox']+=1;continue
            n=q['n']
            by[h].add(n)
            r=Q[h,q['i'],q['at'],q['face'],q['later']]['radius']
            box,word,idx,at=dim
            checks=[]
            for a in (15,30):
                for factor in (.025,.05):
                    fits=[k for k in range(1,106) if count(box,r,k,factor,math.radians(a))==n]
                    pred=count(box,r,word,factor,math.radians(a))
                    label=f'{a}:{factor}'
                    tallies[label+':perCasePreset']+=bool(fits)
                    tallies[label+':storedWord']+=pred==n
                    for k in fits:best[label][k]+=1
                    checks.append((label,pred,fits))
            tallies['scoped']+=1
            proof.append(dict(h=h,i=q['i'],at=q['at'],native=q['face'],cache=q['displayIndex'],
                              n=n,boxStream=idx,boxAt=at,word=word,checks=checks))
    assert not W
    print(json.dumps(dict(counts=tallies,best={k:v.most_common(8)for k,v in best.items()},
                          byFile={k:sorted(v)for k,v in by.items()},rows=sorted(proof,key=lambda x:(x['h'],x['cache']))),
                     indent=1,sort_keys=True))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
