"""Bind the three earlier support checks to their exact archive body."""
from pathlib import Path
import json,lzma,sys
p,proof=map(Path,sys.argv[1:])
g=json.loads(lzma.decompress(proof.read_bytes()) if proof.suffix=='.xz' else proof.read_bytes())
r=next(x for x in json.load(lzma.open(p/'EXP1756/proof.json.xz')) if x['h']==g['h'])
targets={5554:{-1:0,1:1},5848:{-1:0,1:0},6847:{-1:0,1:-1}}
for k,a in targets.items():
    [prior]=[q for q in r['rows'] if q.get('ownership',{}).get('edge')==k]
    assert prior['source']['expandedDigest']==g['digest']
    o=prior['ownership']; assert o['body']==g['body']==1 and o['visibleMember']==1 and o['peer'][1]=='PLANE'
    x=g['priorHits'][str(k)]
    assert len(x)==2 and all(z[0]==k and z[2] in o['faces'] and z[3]==o['peer'][0] for z in x)
    assert [z[7] for z in x]==['+','+'] or [z[7] for z in x]==['-','-']
    q=x[0][7]
    signs={(-1 if (i==0)==(q=='+') else 1):z[6] for i,z in enumerate(x)}
    assert signs==a,(k,signs,a)
