from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import json,sys

S=Path(sys.argv[1]); prescribed=json.loads((S/'EXP2268/proof.json').read_bytes())
targets={(x['h'],x['frame'],x['surface'],'v') for x in prescribed['sources'] if x['rawEvaluatorRefusal']}
out={}
for group,path in zip(('original','net'),sys.argv[2:]):
    rows=json.loads(Path(path).read_bytes())
    total=Counter()
    states=Counter()
    strict=defaultdict(list)
    remainder=Counter()
    evidence=[]
    for f in rows:
        states[f['status']]+=1
        total.update(f.get('counts',{}))
        for r in f.get('rows',[]):
            key=(f['h'],f['digest'],r['surface'],r['axis'])
            if key in targets:
                evidence.append(key)
            if r['state'].startswith('strict'):
                strict[(f['code'],r['axis'],r['periodic'],r['physical']-r['declared'])].append((key,r['directFace'] is not None,r['controlsRejected']))
            else:
                remainder[(r['state'],f['code'],r['axis'])]+=1
    out[group]=dict(status=states,counts=total,exp2268Matches=len(set(evidence)),
                    strict=[dict(code=k,rows=len(v),files=len({e[0][0] for e in v}),reciprocalFace=sum(e[1] for e in v),
                                 allControlsReject=sum(all(e[2]) for e in v),outsidePriorFrameSum=sum(e[0] not in targets for e in v))
                            for k,v in sorted(strict.items())],
                    otherTails=[[k,v] for k,v in sorted(remainder.items())])
print(json.dumps(out,sort_keys=True,separators=(',',':')))
