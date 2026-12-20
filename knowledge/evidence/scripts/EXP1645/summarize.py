"""Keep only unique, unshifted footer pairs in currently outside ranges."""
from collections import Counter
import json
from pathlib import Path
import sys

scope=json.loads(Path(sys.argv[1]).read_text())
target={(h,i,z):(a,c) for h,c,i,a,z in scope['rows']}
original=json.loads(Path(sys.argv[2]).read_text())
net=json.loads(Path(sys.argv[3]).read_text())
counts={}
rows=[]
exceptions=[]
for kind,data in [('original',original),('net',net)]:
    c=Counter()
    files=set()
    controls=[]
    for r in data:
        own=next((t['variants'] for t in r['tests'] if t['cfg']==r['cfg']),None)
        assert own and own[2]['byFaceId']==1 and len(own[2]['pairSource'])==1
        if kind=='original':
            source=target.pop((r['h'],r['i'],r['z']),None)
            if source is None:
                continue
            a,code=source
            assert a<=r['z']-8 and code==r['c']
        files.add(r['h'])
        q=own[2]
        source=q['pairSource'][0]
        c['candidates']+=1
        c['paired'+source[0].title()]+=1
        c['member'+str(source[3])]+=1
        c['matchingNameOnFace']+=source[-1]
        c['onlyEarlierNameSomeFaceOnBody']+=q['ownerAndStamp']>0 and not source[-1]
        c['transmitIndexFullPair']+=q['byFaceIndex']>0
        siblings=[]
        for x in r['tests']:
            if x['cfg']==r['cfg']:
                continue
            for b in x['variants'][2]['pairSource']:
                siblings.append([x['cfg'],b[0],b[1],b[3],b[5]==source[5]])
        c['withSiblingPair']+=bool(siblings)
        c['sameSiblingPayload']+=any(s[-1] for s in siblings)
        c['differentSiblingPayload']+=any(not s[-1] for s in siblings)
        shifts=[v['byFaceId'] for j,v in enumerate(own) if j!=2]
        if any(shifts):
            c['shiftedAlternatives']+=1
            exceptions.append([r['h'],r['i'],r['cfg'],r['z'],shifts])
        elif kind=='original':
            rows.append([r['h'][:8],r['i'],r['z']-8,r['z']-4,'componentProperties.nativeBodyAtomLE32'])
            rows.append([r['h'][:8],r['i'],r['z']-4,r['z'],'componentProperties.nativeFaceNodeIdLE32'])
        if siblings or r['h'].startswith('d0d61cde'):
            controls.append([r['h'],r['i'],r['cfg'],r['z'],source,siblings])
    c['files']=len(files)
    c['basePhysicalRowEnds']=len({(r['h'],r['i'],r['z']) for r in data})
    c['uniquePhysicalRowEnds']=c['candidates'] if kind=='original' else c['basePhysicalRowEnds']
    counts[kind]=dict(counts=c,controls=controls)
assert not target
assert len({tuple(r[:4]) for r in rows})==len(rows)
print(json.dumps(dict(summary=counts,shifted=exceptions,proposed=sorted(rows)),
                 sort_keys=True,separators=(',',':')))
