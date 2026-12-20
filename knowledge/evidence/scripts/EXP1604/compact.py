"""Keep exact shared native atom evidence without storing state geometry."""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import sys

M=json.load(open(sys.argv[1]))
summary=Counter()
rows=[]
parts=set()
codes=set()
proposed=[]
for f in M:
    summary['candidateStreams']+=1
    summary['readableStreams']+=bool(f.get('read'))
    for r in f['rows']:
        p=r['p']
        hit=r['hits']
        shifted=any(r['shifted'][1:])
        keep=bool(hit) and r['rawAliasEquals'] and not shifted
        st={(w[0],w[1])for w in hit}
        owners=defaultdict(set)
        faces=defaultdict(set)
        for i,j,atom,body,face in hit:
            owners[i,j].add(body)
            faces[i,j].add(face)
        if keep:
            assert r['shifted'][0] and r['alias']
            assert all(len(x)==1 for x in owners.values())
            codes.add(f['code'])
            parts.add(f['h'])
            proposed.extend([[f['h'],f['stream'],p-4,p,'componentBody.repeatedNativeAtomLE32'],
                             [f['h'],f['stream'],p,p+4,'componentBody.nativeAtomLE32']])
        summary['comparable']+=1
        summary['exact']+=bool(hit)
        summary['pairExact']+=keep
        summary['pairExactSeveralStates']+=keep and len(st)>1
        summary['pairExactSeveralBodyIndices']+=keep and r['matchedBodyCount']>1
        summary['counterShift']+=shifted
        summary['pairExactSameStateMultipleFaces']+=keep and any(len(x)>1 for x in faces.values())
        summary['pairExactOtherAtomsAtName']+=keep and r['expectedAtomCount']>1
        q=dict(h=f['h'],stream=f['stream'],code=f['code'],config=f['cfg'],p=p,observed=r['observed'],
               hits=len(hit),states=len(st),matchingBodyIndices=r['matchedBodyCount'],aliasesEqual=r['rawAliasEquals'],
               kept=keep,shifted=r['shifted'],first=(hit or [None])[0])
        rows.append(q)
mode=sys.argv[2]
assert (summary['pairExact'],len(parts))==((1001,101)if mode=='original'else(5407,762))
if mode=='original':
    Path(sys.argv[3]).write_text(json.dumps(sorted(proposed),separators=(',',':'))+'\n')
print(json.dumps(dict(summary=summary,codes=sorted(codes),parts=len(parts),rows=rows,
        layoutAndNativeSummarySHA256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()),
        sort_keys=True,separators=(',',':')))
