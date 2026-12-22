from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import lzma
from struct import unpack
import sys

S,P=map(Path,sys.argv[1:])
rows=json.loads(P.read_bytes())
B={r['h']:r for r in json.loads((S/'EXP2231/proof.json').read_bytes())}
Q={r['h']:r for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows']
   if r.get('primaryFaces',0)>0 and r['sel']['selected'] is not None and not r['primaryUnreadable']}
assert len(rows)==len(Q)==1178
cohort={}
missing=[]
for group in ('original','net'):
    rr=[r for r in rows if r['group']==group]
    summary=dict(files=len(rr),codeCount=len({r['code'] for r in rr}),savedSlots={},positiveOwnerRelation={})
    for x in rr:
        h=x['h']; pin=Q.pop(h)
        assert (x['cfg'],x['code'],x['primaryFaceCount'])==(pin['sel']['selected'],pin['code'],pin['primaryFaces'])
        if h in B:
            assert {k:v for k,v in x.items() if k!='witness'}==B.pop(h)
        face_delta=x['rawFaceCount']-x['primaryFaceCount']
        if face_delta:
            exc=[n for n in pin['excluded'] if n[0]=='primary' and n[1]==0]
            assert face_delta==sum(n[2] for n in exc)
            missing.append(dict(h=h,c=x['code'],cfg=x['cfg'],raw=x['rawFaceCount'],kept=x['primaryFaceCount'],exclusions=exc))
        for w in x['witness']:
            assert w['cmp']=='equal'
            a,b,local=w['nativeWord']
            c,d,body=w['bodyWord']
            assert b-a==d-c==8 and local==body and w['id']!=w['owner']
            value,=unpack(('<' if w['littleEndian'] else '>')+'d',bytes.fromhex(body))
            assert value>0
    for key in ('BODY','EDGE','FACE','VERTEX'):
        physical=Counter();relation=Counter()
        for r in rr:
            physical.update(r['count'][key]);relation.update(r['positiveRelativeToOwnedBody'][key])
        summary['savedSlots'][key]=physical
        summary['positiveOwnerRelation'][key]=relation
    summary['equalToleranceFiles']=sum(bool(x['witness']) for x in rr)
    cohort[group]=summary
assert not B and not Q
assert len(missing)==1 and missing[0]['h'].startswith('d0d61cde')
print(json.dumps(dict(sourceSHA256=sha256(P.read_bytes()).hexdigest(),sourceGroups=cohort,
                      selectedFaceCountDifferences=missing),sort_keys=True,separators=(',',':')))
