"""Join modern and OLE physical allocation censuses, without changing extracted labels."""
import base64,collections,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=d['prior'].encode()
    original=base64.b64decode(d['original'])
    parts=[base64.b64decode(x)for x in d['netParts']]
    old=[base64.b64decode(x)for x in d['previous']]
    ole=[base64.b64decode(x)for x in d['ole']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2604/ledger.json').read_bytes()
    original=(D/'original.json.xz').read_bytes()
    parts=[(D/f'net.part{j:02}.xz').read_bytes()for j in range(2)]
    old=[(S/f'EXP2601/{m}.json.xz').read_bytes()for m in ('original','net')]
    ole=[(S/f'EXP2604/{m}.json.xz').read_bytes()for m in ('original','net')]
net=b''.join(parts)
assert digest(prior)=='8383afaaa464c582af33d882c9c4eac61f88866de35d2729d770b8d7becbc087'
assert digest(original)=='be709899dd0f2c58ff1668d98d0288ce9082593c03f26f14104d21452c236c09'
assert tuple(map(digest,parts))==('24ce71ac2172fd5a22626adbba17fa38ac81797e5e1e1bf49cd82a4bada1abcc','146ee7bc0d21e5ea27dc338ecfebc5d8efbbe3de1679aeb53e48769a3e0a91ff')
assert digest(net)=='0ed499b2b97247c40e031dc2c29a282461fbcca8401ce2440bc61832538d5115'
assert tuple(map(digest,old))==('748fe177efeb535a8f56b9be24ed1c914dea019d9c2c44e3449916e97e382bae','733a6ae7536baa2dac4e58305d31c5478d97cfe5f6b7abbcf11a6326109a085d')
assert tuple(map(digest,ole))==('2d69d09e7e26d3b3b40454b712002868f6f521c84107956a7b83772655ed6722','d7da63ef4a9730bd5c9be31f91e2d961a25c99228de535f709a8d985ae86631f')
p=json.loads(prior);assert p['through']==2604 and p['offsetNamespaces']['extracted']==6386852 and not p['counts']and not p['extractedDelta']
A=(S/'EXP186/atlas.json.xz').read_bytes();assert digest(A)=='be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f'
A=lzma.decompress(A);assert digest(A)=='a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c'
atlas=json.loads(A)
O,N=[json.loads(lzma.decompress(b))for b in (original,net)]
physical={};fileSets=[]
for mode,Q,P,L,files,skip,n,spans,e,free in zip(('original','net'),(O,N),old,ole,(178,661),(39,339),(60387033,86806100),(42161,154379),(7895,28901),(0,10)):
    assert not Q['refused']and len(Q['rows'])==files
    C=Q['counts'];assert C['completeCoverage']==C['modern']==files and C['oleSkipped']==skip and C['physicalBytes']==n and C['spans']==spans and C['entries']==e
    assert C['filler']==files-free and C.get('fillerFree',0)==free
    D=json.loads(lzma.decompress(P));previous={r[0]:r for r in D['rows']}
    M=json.loads(lzma.decompress(L));assert M['counts']['completeCoverage']==skip and not M['refused']
    allFiles=[];total=collections.Counter();freeCodes=collections.Counter();freeBytes=freeEntries=0
    for h,size,eo,count,sp,widths,blocks,counts,recHash,hs,form in Q['rows']:
        oldrow=previous.pop(h)
        assert (size,eo,count,recHash)==(oldrow[2],oldrow[3],oldrow[4],oldrow[-1])
        assert sum(counts.values())==size
        total.update(counts);allFiles.append([h,size])
        if form=='fillerFree':
            assert widths==[0,0,0]and blocks==[0,0,0,0]
            assert set(counts)=={'fileHeader','local','deflate','central','end'}
            freeCodes[oldrow[1]]+=1;freeBytes+=size;freeEntries+=count
        else:
            assert form=='filler'and 85<=widths[0]<=100 and 101<=widths[1]<=116 and 42<=widths[2]<=57
        if mode=='original':
            c,kind,sz,oldSpans,*_=atlas.pop(h);assert kind=='modern'and size==sz
            merged=[]
            for a,z,k,*_ in oldSpans:
                if merged and merged[-1][1]==a and merged[-1][2]==k:merged[-1][1]=z
                else:merged.append([a,z,k])
            assert digest(json.dumps(merged,separators=(',',':')).encode())==hs
    assert not previous
    assert dict(total)==Q['totals']and sum(total.values())==n
    for h,size,*_ in M['rows']:
        allFiles.append([h,size])
        if mode=='original':
            assert atlas[h][1]=='ole'and atlas.pop(h)[2]==size
    assert len({r[0]for r in allFiles})==files+skip
    physical[mode]=dict(files=files+skip,modernFiles=files,oleFiles=skip,modernBytes=n,oleBytes=M['counts']['physicalBytes'],totalBytes=sum(r[1]for r in allFiles),fillerFreeFiles=free,fillerFreeSaveCodes=dict(freeCodes),fillerFreeBytes=freeBytes,fillerFreeEntries=freeEntries)
    if mode=='net':
        manifest=dict(records=sorted(allFiles),members=1000,bytes=sum(r[1]for r in allFiles))
        assert manifest['bytes']==186643540
        manifestSHA=digest(json.dumps(manifest,separators=(',',':')).encode()+b'\n')
        assert manifestSHA=='f99d75a23bbf23dc331eaef17dfcd3d6cdfb936e2869a41ee9f01d8b7b48add5'
    fileSets.append({r[0]for r in allFiles})
assert not atlas and not fileSets[0]&fileSets[1]
assert physical['original']['totalBytes']==81468633 and physical['net']['totalBytes']==186643540
physical['combined']=dict(files=1217,bytes=268112173,physicalOutside=0,physicalOverlap=0,extractedOutside=6386852)
physical['netManifestSHA256']=manifestSHA
ledger=dict(p,through=2605,priorLedgerSHA256=digest(prior))
pins={'EXP2604/ledger.json':digest(prior),'EXP2604/original.json.xz':digest(ole[0]),'EXP2604/net.json.xz':digest(ole[1]),'EXP2601/original.json.xz':digest(old[0]),'EXP2601/net.json.xz':digest(old[1]),'EXP186/atlas.json.xz':'be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f','reader-7fc7a2e/src/container/modern.js':'fe8b393301d0dd2c2af9c6138de950ca4ccb943b2f1528c451e9a2c148ea60f8','EXP1448/net-input.json':manifestSHA}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins,physical=physical),sort_keys=True,separators=(',',':')))
