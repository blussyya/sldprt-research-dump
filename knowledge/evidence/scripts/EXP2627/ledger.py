"""Audit the legacy post-log word and exact direct metadata lead."""
import sys,json,lzma,base64,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    raw=[]
    for line in sys.stdin:
        if line.strip()=='END':break
        raw.append(line.strip())
    d=json.loads(''.join(raw))
    P=[base64.b64decode(v)for v in d['proofs']]
    sources=[base64.b64decode(v)for v in d['sources']]
    chain=[base64.b64decode(v)for v in d['chain']]
else:
    D=Path(sys.argv[2]).resolve()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    sources=[(S/f'EXP{n}/original.json.xz').read_bytes()for n in(2575,2576,2618)]
    chain=[(S/f'EXP{n}/ledger.json').read_bytes()for n in range(2618,2627)]
assert tuple(map(digest,P))==('6f7b4f901f2e0b7378f69d67b2f5e057f5ef89df291dd0f1cee79d2c49d1bec9','98a9cf931909fce8651104baddf24a3941691ff0268b9d17ef6f0198bae27886')
assert tuple(map(digest,sources))==('694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6','be38585212414254859d29bd9fd20bcdef9d0faab9734acb4cd6a2734ad222de','c1b604bdddf9d2e8eb26c5172478841e566586ff0ef1b86d3ccc15a7ee7d2528')
assert digest(chain[0])=='06fb07db9c1eca2c38e22fc2f7bc4958e8d81f54d39ba8ad270c1563bab0e8df'and digest(chain[-1])=='e71a839db84684f786a0b56ab9c8403b0a2cc596652f7e1b3b740d7b58f49caf'
A,B,E=[json.loads(lzma.decompress(x))for x in sources];O,N=[json.loads(lzma.decompress(x))for x in P]
assert O['counts']==dict(directLead=1,directLeadExactOldPattern=1,directShiftTests=4,exactOldPatternShiftMatches=0,exactOldPatternShiftTests=4,nonzeroUpper16Zero=3,prefixRead=3,secondWords=3,streams=3)
assert N['counts']==dict(directLead=774,directLeadExactOldPattern=2,directShiftTests=3096,exactOldPatternShiftMatches=0,exactOldPatternShiftTests=8,modernFullRead=992,modernFullRefused=6,nonzeroUpper16Zero=992,prefixRead=998,prefixRefused=2,secondWords=992,streams=1000)
assert not O['refused']and not N['refused']and not O['shifted']and not N['shifted']and len(O['rows'])==3 and len(O['direct'])==1 and len(N['direct'])==2
assert O['distinctDirectLeadDigests']==1 and N['distinctDirectLeadDigests']==338
known={};sizes={};gaps={}
for h,i,c,n,hs,end,gg in E['scopes']:
    assert (h,i)not in sizes;sizes[h,i]=[c,n,hs,end];gaps[h,i]=gg
for h,c,i,n,hs,end,tot,spans in A['rows']:
    assert sizes[h,i]==[c,n,hs,end] and spans[0][0]==0 and spans[-1][1]==end and all(x[1]==y[0]for x,y in zip(spans,spans[1:]))
    known[h,i]=list(spans)
for h,c,i,n,hs,end,spans in B['rows']:
    assert sizes[h,i]==[c,n,hs,end]
    known[h,i]+=spans
for (h,i),rr in known.items():
    cur=0;G=[]
    for a,z,k in sorted(rr):
        assert cur<=a<z<=sizes[h,i][1]
        if cur<a:G.append([cur,a])
        cur=z
    if cur<sizes[h,i][1]:G.append([cur,sizes[h,i][1]])
    assert G==gaps[h,i]
assert sum(z-a for gg in gaps.values()for a,z in gg)==246
previous=None;spans0=collections.defaultdict(list)
for n,raw in zip(range(2618,2627),chain):
    p=json.loads(raw);assert p['through']==n and(previous is None or p['priorLedgerSHA256']==previous)
    previous=digest(raw)
    for h,i,j,rr in p['extractedDelta']:
        if(h,i)not in sizes:continue
        assert n in(2618,2626)and j is None
        for a,z,k,*_ in rr:
            assert any(x<=a<z<=y for x,y in gaps[h,i])and not any(a<y and x<z for x,y,k0 in spans0[h,i])
            spans0[h,i].append([a,z,k])
assert sum(len(rr)for rr in spans0.values())==9 and sum(z-a for rr in spans0.values()for a,z,k in rr)==134
assert p['offsetNamespaces']['legacyHeaderOutside']==112 and p['offsetNamespaces']['extracted']==6379954
assert sum(p['counts'].values())==116 and len(p['extractedDelta'])==1
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[]
def add(h,i,a,z,k,w):
    assert any(x<=a<z<=y for x,y in gaps[h,i])
    assert not any(a<y and x<z for x,y,*_ in known[h,i]+spans0[h,i]+delta[h,i])
    counts[k]+=z-a;delta[h,i].append([a,z,k,2627,'plain']);proposal.append([h,i,a,z,k,'outside',w])
for h,i,c,n,hs,end,w,shape,form in O['rows']:
    assert sizes[h,i]==[c,n,hs,end]and w==[end+4,end+8]and shape
    assert any([x,y]==[end,end+4]and k=='legacyHeader.corroboratedUnixSecondsLE32'for x,y,k in spans0[h,i])
    add(h,i,*w,'legacyHeader.postLogSecondWordUnknownLE32',[hs,form])
D='9b1eda5087e3143770a02d70d52263edeb59b1cd091299fa6c1a1e288364314c'
assert all(r[7]==D and not r[8]for r in O['direct']+N['direct'])
assert {r[2]for r in N['direct']}=={4400,11000}
h,i,c,n,hs,a,z,dg,shift=O['direct'][0]
assert sizes[h,i]==[c,n,hs,a-8]and c==1950 and z-a==6
assert [z,z+19,'legacyHeader.literalClassDeclaration']in known[h,i]
add(h,i,a,z,'legacyHeader.directExternalLeadExactMetadataPattern',[hs,dg,[[r[0],r[1],r[5],r[6]]for r in N['direct']]])
assert len(proposal)==4 and counts=={'legacyHeader.postLogSecondWordUnknownLE32':12,'legacyHeader.directExternalLeadExactMetadataPattern':6}
left=dict(p['offsetNamespaces']);left['legacyHeaderOutside']-=18;left['extracted']-=18
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Header']+=116
ledger=dict(p,through=2627,priorLedgerSHA256=digest(chain[-1]),priorOverlaySpanCount=p['priorOverlaySpanCount']+4,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={f'EXP{n}/original.json.xz':digest(b)for n,b in zip((2575,2576,2618),sources)}
pins.update({f'EXP{n}/ledger.json':digest(b)for n,b in zip(range(2618,2627),chain)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
