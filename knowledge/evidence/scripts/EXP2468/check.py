from collections import defaultdict,Counter
from pathlib import Path
import json,sys

prior=Path(sys.argv[1]);old=json.loads(prior.read_bytes());result=json.load(sys.stdin)
assert old['scope']==result['scope'] and old['counts']==result['counts']
counts=defaultdict(Counter); rows=[]
A=defaultdict(list)
names=('atom','lastModifier','entityStamp','expandedBytes','entryOrdinalZeroBased','entryOrdinalOneBased','archiveFrameOrdinal')
for f,g in zip(result['frames'],old['frames'],strict=True):
    v=f.pop('probes'); references=f.pop('comparators')
    assert f==g
    A[f['h'],f['i']].append((f,v,references))
    if v is None:
        assert f['mode']=='named' and f['header']['layout']==10
        counts['shortHeader']['noUnassignedWord']+=1
for fs in A.values():
    for j,(f,v,references) in enumerate(fs):
        if v is None:continue
        mode=f['mode']
        counts[mode]['words']+=1
        counts[mode]['positiveWord']+=v['saved']>0
        counts[mode]['zeros']+=v['saved']==0
        shifted=[0]*4
        tests={}
        for i,name in enumerate(names):
            x=references[i]
            rivals=[fs[a][2][i] for a in (j-1,j+1) if 0<=a<len(fs)]
            has=x is not None and x>1
            bad=[t for t in rivals if t is not None and t>1 and t!=x]
            exact=v['saved']==x if has else None
            sh=[u==x for u in v['shifted']] if has else []
            counts[mode][name+'PositiveComparators']+=has
            counts[mode][name+'Matches']+=exact is True
            counts[mode][name+'WrongFrameComparators']+=len(bad)
            counts[mode][name+'WrongFrameMatches']+=sum(v['saved']==t for t in bad)
            for k,a in enumerate(sh):
                counts[mode][name+'Shift'+str(k)]+=a
            tests[name]=[has,exact,sh,len(bad),sum(v['saved']==t for t in bad)]
        rows.append(dict(h=f['h'],i=f['i'],j=f['j'],cfg=f['cfg'],c=f['c'],mode=mode,
                         expandedDigest=f['expandedDigest'],frame=f['frame'],wordAt=v['at'],wordWidth=v['width'],
                         wordIsZero=v['saved']==0,tests=tests))
assert counts['named']['words']==164 and counts['continuation']['words']==8 and counts['shortHeader']['noUnassignedWord']==117
print(json.dumps(dict(scope=old['scope'],counts=counts,rows=rows),sort_keys=True,separators=(',',':')))
