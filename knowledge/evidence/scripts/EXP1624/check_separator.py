"""Compare internal zero words with independent native loop boundaries."""
import json
import sys
from collections import Counter,defaultdict
from hashlib import sha256

families=defaultdict(list)
for r in json.load(sys.stdin):
    families[r['h']].append(r)
P=[]
for h,rows in sorted(families.items()):
    records=defaultdict(list)
    counts=Counter()
    samples=[]
    words=[]
    for r in rows:
        records[r['source']].append(r)
        v=r['v']
        loops=[len(x['rows'])for x in r['loops']]
        pos=[(i,x)for i,x in enumerate(v)if x]
        zeros=[i for i,x in enumerate(v)if not x]
        counts['records']+=1
        counts['words']+=len(v)
        counts['positiveWords']+=len(pos)
        counts['extraZeros']+=len(zeros)
        counts['nativeLoops']+=len(loops)
        full=len(pos)==sum(loops)+1
        if full:
            counts['allLoopsRepresentedInCount']+=1
        else:
            assert len(pos)-1 in loops and len(loops)>1 and not zeros
            counts['singleLoopCountOnly']+=1
        if len(loops)==1:
            assert not zeros
            counts['oneLoop']+=1
        elif full:
            assert loops==[1,1] and len(pos)==3 and zeros==[2]
            assert all(v[2+d]!=0 for d in (-1,1))
            counts['twoSingleFINLoopsWithSeparator']+=1
            samples.append([r['stream'],r['q']+2+2*zeros[0],r['face'],r['source'],[l['loop'] for l in r['loops']]])
        for i in range(1,len(pos)):
            a,x=pos[i-1]
            b,y=pos[i]
            counts['successivePositiveWords']+=1
            counts['stepTwo']+=y-x==2
            counts['stepAcrossSeparatorIsTwo']+=b>a+1 and y-x==2
        words.extend(x for _,x in pos)
    assert len(set(words))==len(words)
    order=[r for source,rr in sorted(records.items(),key=lambda kv:min(x['q']for x in kv[1]),reverse=True)for r in sorted(rr,key=lambda x:x['q'])]
    seq=[[x for x in r['v']if x]for r in order]
    assert len(seq)==len(rows) and not any(not v for v in seq)
    counts['rowsInOppositeTableOrder']=len(seq)
    for a,b in zip(seq,seq[1:]):
        counts['rowGapFive']+=b[0]-a[-1]==5
    assert counts['rowGapFive']==len(seq)-1 and seq[0][0]==50
    counts['nonStepTwoAfterFirstTransition']=sum(b-a!=2 for seq0 in seq[1:]for a,b in zip(seq0,seq0[1:]))
    assert counts['nonStepTwoAfterFirstTransition']==0
    P.append(dict(h=h,counts=dict(counts),exactSeparators=sorted(samples),orderedNumberDigest=sha256(json.dumps(seq,separators=(',',':')).encode()).hexdigest(),
                  firstBetweenCodes=seq[0][1]-seq[0][0]))
assert sum(r['counts']['records']for r in P)==933 and sum(len(r['exactSeparators'])for r in P)==21
print(json.dumps(P,sort_keys=True,separators=(',',':')))
