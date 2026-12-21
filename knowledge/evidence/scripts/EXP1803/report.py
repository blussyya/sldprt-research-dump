"""Check fixed frame and field baselines before proposing checked BODY pointer spans."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

original,net,census,root,out=map(Path,sys.argv[1:])
O,N=[json.loads(x.read_bytes()) for x in [original,net]]
C=json.loads(census.read_text())
assert C['complete']==1000
assert len(O)==289 and len(N)==999
base={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(root/'EXP1688/proof.json.xz'))['frames']}
p=json.loads((root/'EXP1779/residual-proof.json').read_text())
totals=Counter();byCode=defaultdict(Counter);delta=[]
for r in O:
    k=(r['h'],r['stream'],r['frame'])
    assert k in base and all(r[t]==base[k][t] for t in ('expandedDigest','streamDigest','config','code','bytes'))
    assert len(r['rows'])==1 and r['rows'][0][0]==1
    ranges=[]
    for k0,(x,y,v),label,n,ctrl in r['rows'][0][1]:
        field='BODY.'+k0+'|p'
        totals[field]+=y-x;byCode[str(r['code'])][field]+=y-x
        assert y-x==2 and 0<=x<y<=r['bytes'] and not any(c[2] for c in ctrl)
        if label=='literalNull' or label.endswith('.boundRoster'):
            status='storedNull' if label=='literalNull' else 'ownedRosterHead'
            ranges.append([x,y,'localBody.'+k0+'.'+status,1803,'plain'])
    ranges.sort()
    assert sum(y-x for x,y,*_ in ranges)>0 and all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    delta.append([*k,ranges])
assert len(totals)==25 and sum(totals.values())==13532
assert all(p['remainingByDeclaredField'][k]==v for k,v in totals.items())
assert all(p['remainingBySaveCode'][c][k]==v for c,cv in byCode.items() for k,v in cv.items())
assert sum(len(v) for *_,v in delta)==6210
assert sum(y-x for *_,v in delta for x,y,*_ in v)==12420
assert sum(len(r['rows']) for r in N)==1061
assert sum(len(r['worlds']) for r in N)==999 and all(len(r['worlds'])==1 and r['worlds'][0][3] is None for r in N)
raw=(json.dumps(delta,separators=(',',':'))+'\n').encode()
out.write_bytes(raw)
counts={}; controls={}
for name,items in [('original',O),('net',N)]:
    conv=Counter();ctl=Counter()
    for r in items:
        conv.update(r['counts'])
        for _,ss in r['rows']:
            for k,word,label,n,ch in ss:
                for _,match,full in ch:
                    ctl['tested']+=1;ctl['isolated']+=match;ctl['contextual']+=full
    counts[name]=dict(conv);controls[name]=dict(ctl)
assert controls=={'original':dict(tested=26718,isolated=9416,contextual=0),
                  'net':dict(tested=83366,isolated=30856,contextual=0)}
print(json.dumps(dict(observations=counts,controls=controls,cohortFrames=dict(original=289,net=999),
    priorDeclaredFieldBytes=dict(totals),noCumulativeUnion=True, originalProposalBytes=12420, originalProposalSlots=6210,
    originalDigest=sha256(original.read_bytes()).hexdigest(),netDigest=sha256(net.read_bytes()).hexdigest(),
    netCensus=sha256(census.read_bytes()).hexdigest(),deltaDigest=sha256(raw).hexdigest()),
    sort_keys=True,separators=(',',':')))

