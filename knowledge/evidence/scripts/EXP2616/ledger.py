"""Close the two XML payloads lexically, retaining opaque application value fields."""
import sys,json,lzma,base64,collections
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin);prior=base64.b64decode(d['prior'])
    proofs=[base64.b64decode(v)for v in d['proofs']]
    oldProofs=[base64.b64decode(v)for v in d['oldProofs']]
    old=[v.encode()for v in d['old']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2615/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    oldProofs=[(S/f'EXP2573/{m}.json.xz').read_bytes()for m in ('original','net')]
    old=[(S/f'EXP{n}/ledger.json').read_bytes()for n in (2546,2573)]
assert digest(prior)=='8990623ab52a422031b9a66bb7a7f15d6aaecc3941a3065a9a3d0274ffff3fe6'
assert list(map(digest,proofs))==["c22076813f1c30b681f5a7ffe1071a3a5eb98c2d975f79c2eaaf039a97608464","083cdb6bfae488d561c0b41b00423508307a09ff57bc74116d2965fd86fd0892"]
assert list(map(digest,oldProofs))==['ded6a2eb5fa77e857cf7036683c134f95f92bc0b84fe78c5cf5baa0101bda4e8','92c2fa865eb6d0d8c87b4afeaafcb7237053ec18a96827822ec8cf420398c536']
assert list(map(digest,old))==['3fd43ccb238616740a72385022f89bae259323d62eba52aa2c0ac3c468ddd732','69801be3cecae31b6d8effccf2e851a38042ea4dae88ccf117ef9ead8b378b34']
O,N=[json.loads(lzma.decompress(x))for x in proofs];prevO,prevN=[json.loads(lzma.decompress(x))for x in oldProofs]
assert N['counts']==prevN['counts']==dict(closed=605,payloadBytes=170,payloads=17,wrapperBytes=949108,wrappers=605,xmlPrefixes=0)
assert not N['rows']and not N['opaque']and not N['syntax']and not N['refused']and not O['refused']
assert O['counts']==dict(prevO['counts'],completeLexicalCover=2,extraSpans=44,textEvents=22)
assert O['syntax']==prevO['syntax']and O['opaque']==dict(xmlIntertagWhitespace=34,xmlOpaqueAttributeValue=334)
assert [r[:-1]for r in O['rows']]==prevO['rows']and len(O['rows'])==2
p=json.loads(prior);assert p['through']==2615 and p['offsetNamespaces']['extracted']==6382762 and p['offsetNamespaces']['thirdPtySTGStoreOutside']==368
keys={(r[0],r[2])for r in O['rows']};spent=collections.defaultdict(list);oldCounts=collections.Counter()
for L in old:
    d=json.loads(L)
    for h,i,j,rr in d['extractedDelta']:
        if(h,i)not in keys:continue
        assert j is None
        for a,z,k,*_ in rr:spent[h,i].append([a,z,k]);oldCounts[d['through']]+=z-a
assert oldCounts=={2546:134,2573:444}
if sys.argv[2]!='--stdin':
    prev=digest(old[-1])
    for n in range(2574,2616):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();D0=json.loads(raw)
        assert D0['through']==n and D0['priorLedgerSHA256']==prev
        prev=digest(raw)
        assert all((h,i)not in keys for h,i,j,rr in D0['extractedDelta'])
    assert prev==digest(prior)
delta=collections.defaultdict(list);proposal=[];counts=collections.Counter()
for h,c,i,sha,chunks,frame,syntax,extra in O['rows']:
    assert frame==[54,56,462,473,473,6]
    assert chunks==[[a,min(a+64,473),2052+a,2052+min(a+64,473)]for a in range(0,473,64)]
    assert len(extra)==22
    previous=sorted(spent[h,i])
    cover=sorted([a,z]for a,z,*_ in previous)
    assert all(2052<=a<z<=2525 for a,z in cover)
    for l,r,k in extra:
        assert k in('xmlOpaqueAttributeValue','xmlIntertagWhitespace')and 56<=l<r<=462
        a,z=2052+l,2052+r
        assert not any(a<v and u<z for u,v in cover)
        cover.append([a,z]);label='nestedCompound.'+k
        delta[h,i].append([a,z,label,2616,'plain']);counts[label]+=z-a
        proposal.append([h,i,a,z,label,'outside',[2052,2525],[sha,l,r]])
    cover.sort()
    assert cover[0][0]==2052 and cover[-1][1]==2525 and all(x[1]==y[0]for x,y in zip(cover,cover[1:]))
assert len(proposal)==44 and counts=={'nestedCompound.xmlOpaqueAttributeValue':334,'nestedCompound.xmlIntertagWhitespace':34}
left=dict(p['offsetNamespaces']);left['thirdPtySTGStoreOutside']-=368;left['extracted']-=368
mapped=dict(p['priorOverlayMappedBytes']);mapped['Config-N-ModelHeader']+=sum(p['counts'].values());assert sum(p['counts'].values())==4
ledger=dict(p,through=2616,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left,priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
pins={'EXP2615/ledger.json':digest(prior),'EXP2546/ledger.json':digest(old[0]),'EXP2573/ledger.json':digest(old[1])}
pins.update({f'EXP2573/{m}.json.xz':digest(v)for m,v in zip(('original','net'),oldProofs)})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
