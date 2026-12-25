"""Audit the five legacy Header ranges and independent modern comparisons."""
import sys,json,lzma,base64,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    P=[base64.b64decode(v)for v in d['proofs']]
    old=[base64.b64decode(v)for v in d['old']]
    oldL=[v.encode()for v in d['oldL']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2617/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    old=[(S/f'EXP{n}/original.json.xz').read_bytes()for n in (2575,2576)]
    oldL=[(S/f'EXP{n}/ledger.json').read_bytes()for n in (2575,2576)]
assert digest(prior)=='47b54e69acddf5f0ef73962c43487879bea924541000c8a9c4000d7d063b2c51'
assert list(map(digest,P))==["c1b604bdddf9d2e8eb26c5172478841e566586ff0ef1b86d3ccc15a7ee7d2528","983ae70e40b8e7cf1784d69be75ce44adc1035ee6a73ca75250060c01d3ab993"]
assert list(map(digest,old))==['694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6','be38585212414254859d29bd9fd20bcdef9d0faab9734acb4cd6a2734ad222de']
assert list(map(digest,oldL))==['2fa8e4f77e5343ec274cfaf968f2c33443f59fe1a3ec19b6c43bdfe063b27fbb','3d6edbca4b878813c211726473341bc5715c729066ef67d97b6a37fc3c7b98e3']
O,N=[json.loads(lzma.decompress(x))for x in P]
A,B=[json.loads(lzma.decompress(x))for x in old]
assert O['counts']==dict(directLead=1,gapBytes=246,listLead=1,listShiftTests=4,nonemptyString=2,prefixRead=3,streams=3,timeMatch=4,timeShiftTests=10,timeTests=223)
assert O['forms']==dict(direct=1,list=1,refused=1)and O['listCounts']=={'1':1}and not any(O['shifted'].values())and not O['copyRows']
assert N['counts']==dict(directLead=774,listLead=218,listShiftTests=872,modernFirstHistory=871,modernFirstLog=763,modernFirstShiftTests=3524,modernFirstWordMatch=881,modernFirstWordTests=992,modernFullRead=992,modernFullRefused=6,prefixRead=998,prefixRefused=2,streams=1000)
assert N['forms']==dict(direct=774,list=218)and N['listCounts']=={'1':169,'2':37,'3':12}and not any(N['shifted'].values())
assert len(N['modernRows'])==992 and len(N['netRefused'])==8
assert len({r[0]for r in N['modernRows']}|{r[0]for r in N['netRefused']})==1000
assert sum(bool(r[8])for r in N['modernRows'])==881 and sum('history'in r[8]for r in N['modernRows'])==871 and sum('log'in r[8]for r in N['modernRows'])==763
assert all(bool(logs)==('log'in sources)and all(0<=a<z<=end and z-a==4 for a,z in logs)for h,i,c,n,hs,end,kind,k,sources,logs in N['modernRows'])
assert collections.Counter(str(r[7])for r in N['modernRows']if r[6]=='list')==N['listCounts']
p=json.loads(prior);assert p['through']==2617 and p['offsetNamespaces']['legacyHeaderOutside']==246 and p['offsetNamespaces']['extracted']==6382394
keys={(r[0],r[2])for r in A['rows']};known={};gaps={};bounds={}
for h,c,i,n,hs,end,tot,spans in A['rows']:
    assert spans[0][0]==0 and spans[-1][1]==end and all(x[1]==y[0]for x,y in zip(spans,spans[1:]))
    known[h,i]={(a,z)for a,z,k in spans if k=='legacyHeader.stampSeconds'}
    fields=[r[-1]for r in B['rows']if r[:6]==[h,c,i,n,hs,end]]
    rr=fields[0]if fields else []
    cur=end;G=[]
    for a,z,k in rr:
        if cur<a:G.append([cur,a])
        cur=z
    if cur<n:G.append([cur,n])
    gaps[h,i]=G;bounds[h,i]=[c,n,hs,end]
assert sorted([h,i,*bounds[h,i],gaps[h,i]]for h,i in keys)==O['scopes']
assert sum(z-a for G in gaps.values()for a,z in G)==246
previous=digest(oldL[-1])
if sys.argv[2]!='--stdin':
    for n in range(2577,2618):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and d['priorLedgerSHA256']==previous
        previous=digest(raw);assert all((h,i)not in keys for h,i,j,rr in d['extractedDelta'])
    assert previous==digest(prior)
delta=collections.defaultdict(list);counts=collections.Counter();proposal=[]
def add(h,i,x,y,k,w):
    assert any(a<=x<y<=z for a,z in gaps[h,i])
    assert not any(x<v and u<y for u,v,*_ in delta[h,i])
    counts[k]+=y-x;delta[h,i].append([x,y,k,2618,'plain'])
    proposal.append([h,i,x,y,k,'outside',w])
for h,i,c,a,z,x,y,sources,logs in O['timeRows']:
    assert bounds[h,i][0]==c and [a,z]in gaps[h,i]and y-x==4 and 'log'in sources and logs and all(tuple(x)in known[h,i]for x in logs)
    add(h,i,x,y,'legacyHeader.corroboratedUnixSecondsLE32',[sources,logs])
for h,i,c,n,hs,end,a,z,k,kind in O['rows']:
    assert bounds[h,i]==[c,n,hs,end]
    if kind=='list':
        assert k==1 and z-a==2
        add(h,i,a,z,'legacyHeader.externalObjectCount',[end,k])
assert len(proposal)==5 and counts=={'legacyHeader.corroboratedUnixSecondsLE32':16,'legacyHeader.externalObjectCount':2}
left=dict(p['offsetNamespaces']);left['legacyHeaderOutside']-=18;left['extracted']-=18
assert not p['counts']and not p['extractedDelta']
ledger=dict(p,through=2618,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2617/ledger.json':digest(prior)}
pins.update({f'EXP{n}/original.json.xz':digest(v)for n,v in zip((2575,2576),old)})
pins.update({f'EXP{n}/ledger.json':digest(v)for n,v in zip((2575,2576),oldL)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
