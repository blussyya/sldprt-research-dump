import base64,gzip,json,lzma,re,sys
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path

S,R=map(Path,sys.argv[1:3]);mode=sys.argv[3]
load=lambda p:json.loads(p.read_bytes())
rank=R.read_bytes()
assert sha256(rank).hexdigest()==load(S/'EXP2297/ledger.json')['rankSHA256']
sys.path.insert(0,str(S/'EXP1238'))
from check_display_to_legacy import layouts,history_versions
sys.path.insert(0,str(S/'EXP358'))
from reference_display_runs import checked_shape
rows=defaultdict(list)
old=defaultdict(list)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    for h,i,a,z,*_ in load(S/f'EXP{n}/proposal.json'):old[h[:8],i].append((a,z))
for n,f,k in ((2181,'delta-and-ledger','delta'),(2283,'ledger','extractedDelta'),
              (2289,'ledger','extractedDelta'),(2297,'ledger','extractedDelta')):
    for h,i,j,ww in load(S/f'EXP{n}/{f}.json')[k]:
        assert j is None
        old[h[:8],i].extend((a,z) for a,z,*_ in ww)
L='referenceDisplay.emptyCString';T='parameterLeadIn.prefixWordsUnknown'
original=[r for r in json.loads(rank)['rows'] if r[5:7]==[L,T] and r[8]=='Config-N-ResolvedFeatures']
assert len(original)==61 and sum(r[4]-r[3] for r in original)==33507
if mode in ('scope','original'):
    for h,i,c,a,z,l,t,n,k in original:rows[h[:8],i].append((c,a,z,n,None))
else:
    candidates=json.loads(lzma.decompress((S/'EXP1238/legacy-display-net.json.xz').read_bytes()))['rows']
    for c in sorted({r['code'] for r in candidates}):
        r=[r for r in candidates if r['code']==c and r['release']!=c]
        for q in r[:8]:rows[q['file'],q['stream']].append((c,q['gapStart'],q['z'],None,q))
if mode=='scope':
    print(json.dumps(dict(rows=original)));sys.exit()
result=[];counts=Counter()
for h,c,ss in map(json.loads,sys.stdin):
    if not any(s==h[:8] for s,_ in rows):continue
    H=[base64.b64decode(b,validate=True) for _,n,b in ss if n.split('/')[-1]=='History']
    assert len(H)==1
    releases={x for x in history_versions(H[0]) if 0<x<=c}
    for i,n,raw in ss:
        for code,a,z,extent,expect in rows.pop((h[:8],i),[]):
            assert c==code and re.fullmatch(r'(?:Contents/)?Config-\d+-ResolvedFeatures',n,re.I)
            b=base64.b64decode(raw,validate=True)
            assert 0<a<z<=len(b) and (extent is None or extent==len(b))
            if mode=='original':
                assert checked_shape(b,a-324)
                assert b[a-4:a]==bytes.fromhex('fffeff00')
            obs=layouts(b,a,z,c,releases)
            if len(obs)!=1:
                counts['shapeRefusal']+=1
                continue
            x,p,u,v,w,release,flag,tail=obs[0]
            if expect is not None:
                assert (x,p,release)==(expect['a'],expect['p'],expect['release'])
            displace=sum(int.from_bytes(b[x+d:x+d+4],'little') in releases for d in (-4,-2,2,4))
            endshift=sum(bool(layouts(b,a,z+d,c,releases)) for d in (-4,-2,2,4) if z+d<=len(b))
            intersection=any(x<q and y<x+4 for y,q in old[h[:8],i])
            counts['pastRelease']+=release<c
            counts['shiftHits']+=displace
            counts['endShiftHits']+=endshift
            counts['alreadyMapped']+=intersection
            counts['matched']+=1
            result.append(dict(h=h,i=i,c=c,start=a,end=z,x=x,release=release,
                               streamSHA256=sha256(b).hexdigest(),alreadyMapped=intersection))
assert not rows
print(json.dumps(dict(counts=counts,rows=sorted(result,key=lambda r:(r['h'],r['i'],r['x']))),sort_keys=True,separators=(',',':')))
