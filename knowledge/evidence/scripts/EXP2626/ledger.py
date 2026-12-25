"""Audit the four new legacy Header ranges and earlier path/name relationships."""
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
    chain=[(S/f'EXP{n}/ledger.json').read_bytes()for n in range(2618,2626)]
assert tuple(map(digest,P))==('491a780f07bda0a14aa982dec272511050922b9edae781cfa6ac3f32ae718e46','7e74da2c72990ea0fd59b7f86e358020a2aece906f4efa84c14a5825983f9d22')
assert tuple(map(digest,sources))==('694de2a34cc18354c42ed5cfe74b08547772f77b774d412db7dadb8e8c4ecaf6','be38585212414254859d29bd9fd20bcdef9d0faab9734acb4cd6a2734ad222de','c1b604bdddf9d2e8eb26c5172478841e566586ff0ef1b86d3ccc15a7ee7d2528')
assert digest(chain[0])=='06fb07db9c1eca2c38e22fc2f7bc4958e8d81f54d39ba8ad270c1563bab0e8df'and digest(chain[-1])=='8a50664a97ed4a3bb54bf6a2e6b61c6bffbd6e2ab6059fada43790509c79afeb'
A,B,E=[json.loads(lzma.decompress(x))for x in sources];O,N=[json.loads(lzma.decompress(x))for x in P]
assert O['counts']==dict(crossPairRejects=2,earlierExactStemPairs=2,earlierPartSuffix=1,indexControlTests=8,laterExactStemPairs=1,legacyBoundedPair=1,legacyDeclarations=15,legacyEligibleClassPairs=2,legacyLaterAdjacentPairs=1,legacyStringBytes=112,legacyTypedReferences=87,pairShiftTests=4,prefixRead=3,streams=3,stringShiftTests=8)
assert not any(O['shifted'].values())and not any(O['wrongIndex'].values())and len(O['rows'])==1 and len(O['refused'])==2
assert N['counts']==dict(modernDeclarations=7181,modernEligibleClassPairs=19,modernFullRead=992,modernFullRefused=6,modernLaterAdjacentPairs=2,modernPairWithCountedLead=0,modernTypedReferences=132524,prefixRead=998,prefixRefused=2,streams=1000)
assert len(N['rows'])==2 and not N['pathPairs']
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
for n,raw in zip(range(2618,2626),chain):
    p=json.loads(raw);assert p['through']==n and(previous is None or p['priorLedgerSHA256']==previous)
    previous=digest(raw)
    for h,i,j,rr in p['extractedDelta']:
        if(h,i)not in sizes:continue
        assert n==2618 and j is None
        for a,z,k,*_ in rr:
            assert any(x<=a<z<=y for x,y in gaps[h,i])
            spans0[h,i].append([a,z,k])
assert len([r for rr in spans0.values()for r in rr])==5 and sum(z-a for rr in spans0.values()for a,z,k in rr)==18
assert p['offsetNamespaces']['legacyHeaderOutside']==228 and p['offsetNamespaces']['extracted']==6380070
assert p['counts']=={'cusProps.boundedPreLiteralOpaqueUnicodeCString':338}
h,i,c,n,hs,end,decls,refs,tags,fs,clock,stop=O['rows'][0]
assert sizes[h,i]==[c,n,hs,end]and c==629 and decls==8 and refs==38
assert tags==[[1497,1499,51],[1499,1501,53]]and fs==[[1501,1517],[1521,1617]]and clock==[1517,1521]and stop==1617
assert any([a,z]==clock and k=='legacyHeader.corroboratedUnixSecondsLE32'for a,z,k in spans0[h,i])
counts=collections.Counter();rr=[];proposal=[]
for (a,z,k)in [(tags[0][0],tags[0][1],'legacyHeader.externalLocalClassTagMatchLE16'),(tags[1][0],tags[1][1],'legacyHeader.fileDefinitionLocalClassTagMatchLE16'),(fs[0][0],fs[0][1],'legacyHeader.checkedPathStemCString'),(fs[1][0],fs[1][1],'legacyHeader.checkedDocumentPathCString')]:
    assert any(x<=a<z<=y for x,y in gaps[h,i])
    assert not any(a<y and x<z for x,y,k0 in known[h,i]+spans0[h,i])
    counts[k]+=z-a;rr.append([a,z,k,2626,'plain']);proposal.append([h,i,a,z,k,'outside',[decls,refs,hs,tags,fs]])
assert len(proposal)==4 and sum(counts.values())==116
existing=[]
for hh,ii,cc,fields,part,kind in O['pathPairs']:
    if kind=='newFraming':
        assert [hh,ii,cc,fields,part]==[h,i,c,fs,True];continue
    assert kind=='existingFraming'
    for a,z in fields:assert [a,z,'legacyHeader.externalOpaqueUnicodeCString'] in known[hh,ii]
    existing.append([hh,ii,cc,fields,part,'exactPathStemPair'])
assert len(existing)==2
left=dict(p['offsetNamespaces']);left['legacyHeaderOutside']-=116;left['extracted']-=116
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['CusProps']+=338
ledger=dict(p,through=2626,priorLedgerSHA256=digest(chain[-1]),priorOverlaySpanCount=p['priorOverlaySpanCount']+36,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]],offsetNamespaces=left)
pins={f'EXP{n}/original.json.xz':digest(b)for n,b in zip((2575,2576,2618),sources)}
pins.update({f'EXP{n}/ledger.json':digest(b)for n,b in zip(range(2618,2626),chain)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins,existingRelationships=sorted(existing)),sort_keys=True,separators=(',',':')))
