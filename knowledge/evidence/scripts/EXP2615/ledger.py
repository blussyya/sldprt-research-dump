"""Audit the single new corroborated external-bridge time word."""
import sys,json,lzma,base64,runpy,io,contextlib
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=base64.b64decode(d['prior'])
    proofs=[base64.b64decode(v)for v in d['proofs']]
    inputs=[base64.b64decode(v)for v in d['inputs']]
    old=[v.encode()for v in d['old']];scope=d['scope'].encode()
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2614/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    inputs=[(S/f'EXP2614/{m}.json.xz').read_bytes()for m in ('original','net')]
    old=[(S/f'EXP{n}/ledger.json').read_bytes()for n in (2530,2594)]
    scope=(D/'original-window.json').read_bytes()
    save=sys.argv;sys.argv=['ledger',str(S),str(S/'EXP2614')]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            V=runpy.run_path(str(S/'EXP2614/ledger.py'))
    finally:sys.argv=save
    h,i,c,a,z,l,r,n=json.loads(scope)
    assert V['remaining'][h,i,a,z]==['Config-N-ModelHeader',c,n,l,r]
assert digest(prior)=='8320c3ff613c8f16f6dfddee649650fee6b89f668af1e8c47eca6de778167acd'
assert list(map(digest,proofs))==["3026842cfb197cbaed8563d3e69d66dba88d848e7d25fa2e26db2125c9a02ea7","dc5339df1c39c82a2869f7a9b09ce62974a60ced308bee67ce787cdb155fd5c2"]
assert list(map(digest,inputs))==["9964193b5d0a5c53341a1491fe052d5b18e6c6aa64eba2f2ca1f3e1f9460de13","14f27ccdfc096c33c989ac2aa2c131ef3d4bb29f786ce98f89735b9b4600499f"]
assert list(map(digest,old))==['7e82abb532e09abe12b571ee645d031756d8f5eb8367aafdcfabb13c5f77630f','7cea968091acc9068954af6b6ea478136dc99d49a5f48fba9c95043a22bffec7']
window=json.loads(scope)
assert window==["c613782bfd23016198567037c323ae95adf4b5f1fe8bfc4df20ea5392f201782",10,18000,6237,6255,"modelHeader.opaqueUnicodeCString","modelHeader.opaqueUnicodeCString",6503]
known={}
for L in old:
    d=json.loads(L)
    for h,i,j,rr in d['extractedDelta']:
        for a,z,k,*_ in rr:
            if 'corroboratedUnixSecondsLE32'in k:known[h,i,a,z]=k
p=json.loads(prior);assert p['through']==2614 and p['offsetNamespaces']['extracted']==6382766
spent={(h,i):rr for h,i,j,rr in p['extractedDelta']}
proposal=[];delta=[];label='modelHeader.externalBridgeCorroboratedUnixSecondsLE32'
for mode,P,I,ns,nf,np in zip(('original','net'),proofs,inputs,(48,45),(10,15),(3,2)):
    Q=json.loads(lzma.decompress(P));D=json.loads(lzma.decompress(I));C=Q['counts']
    assert C==dict(bridges=ns,coreFiles=nf,fixedTimeMatch=np,fixedTimeTests=ns,logRead=ns,shiftTests=3*ns,zeroTests=2*ns)
    assert not any(Q['shifted'].values())and len(Q['positive'])==np
    union={(h,i,c,n,hs,a,z)for h,i,c,n,hs,l,a,z,r,e,_ in D['rows']}
    for h,i,c,n,hs,l,a,z,r,e,ids in D['equal']:
        union.update((h,j,c,n,hs,a,z)for j in [i,*ids])
    assert union=={tuple(r[:7])for r in Q['rows']}and len(union)==ns
    for h,i,c,n,hs,a,z,x,y,sources,log,xml in Q['positive']:
        assert (h,i,c,n,hs,a,z)in union and x==a+2 and y==x+4<=z and sources
        if 'log'in sources:assert log and all(0<=u<v<=a and v-u==4 for u,v in log)
        if 'xmlModified'in sources:assert xml
        if mode!='original':continue
        key=h,i,x,y
        if key in known:
            assert sources==['xmlModified']and h.startswith('a0fc2e29')
            continue
        assert [h,i,c,a,z,*window[5:7],n]==window and sources==['log']and not any(x<v and u<y for u,v,*_ in spent.get((h,i),[]))
        delta.append([h,i,None,[[x,y,label,2615,'plain']]])
        proposal.append([h,i,x,y,label,'outside',window,log])
assert len(proposal)==1 and len(delta)==1
left=dict(p['offsetNamespaces']);left['modelHeaderOutside']-=4;left['extracted']-=4
mapped=dict(p['priorOverlayMappedBytes']);mapped['Header2']+=284;mapped['Config-N-ModelHeader']+=284
ledger=dict(p,through=2615,priorLedgerSHA256=digest(prior),counts={label:4},extractedDelta=delta,offsetNamespaces=left,priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==28646
pins={'EXP2614/ledger.json':digest(prior),'EXP2530/ledger.json':digest(old[0]),'EXP2594/ledger.json':digest(old[1]),'original-window.json':digest(scope)}
pins.update({f'EXP2614/{m}.json.xz':digest(v)for m,v in zip(('original','net'),inputs)})
print(json.dumps(dict(ledger=ledger,proposal=proposal,pins=pins),sort_keys=True,separators=(',',':')))
