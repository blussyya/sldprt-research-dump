"""Assign release and box copies only with the matching witnesses."""
from pathlib import Path
import json,sys
literal,paired,native=map(lambda p:json.loads(Path(p).read_text()),sys.argv[1:4])
out=[]
for r in literal['rows']:
    h,i,p,q=r['h'],r['stream'],r['release'],r['tuple']
    out.append([h,i,p,p+4,'shortReferenceBox.savedReleaseCopyLE32'])
    if r['sources']:
        out.extend([[h,i,q,q+24,'shortReferenceBox.literalCenterCopyMetresF64'],
                    [h,i,q+24,q+32,'shortReferenceBox.literalDiagonalCopyMetresF64']])
    assert r['shifted']==0
by={(q['h'],q['i'],q['a']):q for q in paired['rows']}
for w in native:
    if w.get('noPartition'):continue
    assert all(not x['shifted'] for x in w['states'])
    ref=by[w['h'],w['i'],w['a']]
    matches=[r for s in w['states'] for r in s['matches']
             if r[0]=='wholeBody' and r[1]=='boundedAnalyticEdges' and max(r[5:7])<=4e-18]
    if not matches:continue
    assert len(ref['candidates'])==1 and not ref['candidates'][0][8]
    role='copiedTopologyBounds' if any(r[7] for r in matches) else 'copiedTopologyBoundsNearWitness'
    h,i=w['h'],w['i']
    for q in ref['candidates'][0][:2]:
        out.extend([[h,i,q,q+24,role+'.centerMetresLE64'],
                    [h,i,q+24,q+32,role+'.diagonalMetresLE64']])
assert sum(y-x for _,_,x,y,_ in out)==632
print(json.dumps(sorted(out),separators=(',',':')))
