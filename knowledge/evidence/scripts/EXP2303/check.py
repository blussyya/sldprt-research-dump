import json,sys
from pathlib import Path
q={(r['h'],r['curve'],v['edge'],v['fin']):(r,v) for r in json.loads(Path(sys.argv[2]).read_bytes()) for v in r['uses']}
out=[]
for r in json.load(sys.stdin):
    for v in r['uses']:
        key=(r['h'],r['curve'],v.get('edge'),v.get('fin'))
        if key not in q:continue
        seen,old=q.pop(key)
        assert all(r[k]==seen[k] for k in ('expanded','surface','sp','code','cfg'))
        assert all(v[k]==y for k,y in old.items())
        assert v['member']==1 and v['caseStatus'] and r['supportType']=='OFFSET_SURF'
        a=v['carrier']
        assert a['basisOwner']==[v['body'],'BODY'] and a['peerSameBody']
        assert a['basisSense']==a['offsetSense'] and not a['trueOffsetByte']
        a['endpointVerdict']='withheld: no literal analytic primitive basis'
        out.append(dict(h=r['h'],code=r['code'],cfg=r['cfg'],frame=r['expanded'],edge=v['edge'],fin=v['fin'],face=v['face'],carrier=a))
assert not q and len(out)==14
for r in out:
    a=r['carrier']
    a.pop('plane',None);a.pop('cylinder',None)
print(json.dumps(out,sort_keys=True,separators=(',',':')))
