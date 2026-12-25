"""Audit exact opaque external-record bridge copies in the two remaining header ranks."""
import base64,collections,json,lzma,subprocess,sys
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
def enc(x):return json.dumps(x,separators=(',',':')).encode()
mode=sys.argv[2]
if mode=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    proofs=[base64.b64decode(v)for v in d['proofs']]
    R=[json.loads(lzma.decompress(base64.b64decode(v)))for v in d['rank']]
    spent=json.loads(lzma.decompress(base64.b64decode(d['spent'])))
else:
    D=Path(mode).resolve();prior=(S/'EXP2613/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    R=[]
    p0=S/'EXP2112/rank.py';source=p0.read_text()
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    for kind in ('Header2','Config-N-ModelHeader'):
        context={'__name__':'__main__'}
        s=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):",f"if name=={kind!r}:")
        old=sys.argv;sys.argv=['rank',str(S),'scope']
        try:exec(compile(s[:s.index("totals=Counter(")],str(p0),'exec'),context)
        finally:sys.argv=old
        R.append(context['raw'])
    keyset={h+':'+str(i)for rr in R for h,i,*_ in rr}
    overlays=collections.defaultdict(list);oldCount=oldBytes=0
    def add(h,i,a,z,k,e):
        global oldCount,oldBytes
        assert a<z;oldCount+=1;oldBytes+=z-a
        key=h+':'+str(i)
        if key in keyset:overlays[key].append([a,z,k,e])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k,n)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2614)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();L=json.loads(raw)
        assert L['through']==n and(previous is None or L['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in L['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k,n)
    assert oldCount==28614 and oldBytes==241363 and previous==digest(prior)
    base=json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())
    assert all(h+':'+str(i)not in keyset for h,i,j,rr in base['delta'])
    spent=[[k,sorted(v)]for k,v in sorted(overlays.items())]
assert digest(prior)=='9b4fba2e1a0c51eee5d906516ee3a000bb80fd4e6e08b97c45a455b0286baedc'
assert [digest(enc(r))for r in R]==['2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca','acc5a6a22cebefc56e2c42179611adc2f9e484ece1e4901ebed4b34cd1d242e3']
assert digest(enc(spent))=='f92b299e54252e29cea46971f7338deb1ea3a73bba56179e1b7c8f546f832ac8'
assert sum(len(v)for k,v in spent)==5098 and sum(z-a for k,v in spent for a,z,*_ in v)==45150
assert list(map(digest,proofs))==["9964193b5d0a5c53341a1491fe052d5b18e6c6aa64eba2f2ca1f3e1f9460de13","14f27ccdfc096c33c989ac2aa2c131ef3d4bb29f786ce98f89735b9b4600499f"]
old=dict(spent);p=json.loads(prior)
assert p['through']==2613 and p['offsetNamespaces']['extracted']==6383334 and not p['counts']and not p['extractedDelta']
remaining={};oldkeys={}
for kind,RR,total in zip(('Header2','Config-N-ModelHeader'),R,(39269,32816)):
    count=0
    for h,i,c,a,z,l,r,n,k in RR:
        assert k==kind;key=h+':'+str(i)
        oldkeys[h,i]=kind;cur=a;left=l
        for x,y,label,e in old.get(key,[]):
            if y<=a or x>=z:continue
            assert cur<=x<y<=z
            if cur<x:
                remaining[h,i,cur,x]=[kind,c,n,left,label];count+=x-cur
            cur=y;left=label
        if cur<z:remaining[h,i,cur,z]=[kind,c,n,left,r];count+=z-cur
    assert count==total
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];refused=[]
for mode,P,nb,ns,nf,nu,nbytes in zip(('original','net'),proofs,(32,29),(22,16),(12,8),(38,32),(676,552)):
    Q=json.loads(lzma.decompress(P));C=Q['counts'];assert C['bridges']==nb and C['equalSources']==ns and C['equalTargetReads']==ns
    assert C['equalFiles']==nf and C['equalUnion']==nu and C['equalUnionBytes']==nbytes and C['equalShiftTests']==4*ns
    assert not C['exactSameStreamPeer']and not any(Q['shifted'].values())and not any(Q['equalShifted'].values())
    assert len(Q['rows'])==nb and len(Q['equal'])==ns
    source={(h,i,c,n,hs,l,a,z,r,e)for h,i,c,n,hs,l,a,z,r,e,copy in Q['rows']}
    union=collections.defaultdict(list)
    for h,i,c,n,hs,l,a,z,r,e,ids in Q['equal']:
        assert(h,i,c,n,hs,l,a,z,r,e)in source and len(ids)==1 and ids[0]!=i and 0<=l<a<z<r<=n
        assert z-a==(18 if c>=14000 else 17)
        for j in [i,*ids]:union[h,j,a,z].append([i,c,n,hs,l,r,e])
    assert len(union)==nu and sum(z-a for h,i,a,z in union)==nbytes
    if mode!='original':continue
    for (h,i,a,z),witness in sorted(union.items()):
        kind=oldkeys[h,i];w=witness[0];c,n,hs=w[1:4]
        same=[x for x in witness if x[1:4]==w[1:4]];assert len(same)==len(witness)
        if(h,i,a,z)not in remaining:
            intersects=[rr for rr in old.get(h+':'+str(i),[])if rr[0]<z and a<rr[1]]
            assert intersects and any('zeroBandUnknown'in x[2]or 'corroboratedUnixSecondsLE32'in x[2]for x in intersects)
            refused.append([h,i,a,z,intersects]);continue
        assert remaining[h,i,a,z][:3]==[kind,c,n]
        label='headerLog.externalBridgeExactCopyUnknown'if kind=='Header2'else'headerArchiveCopy.externalBridgeExactCopyUnknown'
        assert not any(a<y and x<z for x,y,*_ in old.get(h+':'+str(i),[]))
        counts[label]+=z-a;delta[h,i].append([a,z,label,2614,'plain'])
        proposal.append([h,i,a,z,label,'outside',remaining[h,i,a,z],witness])
assert len(refused)==6 and len(proposal)==32 and counts=={'headerLog.externalBridgeExactCopyUnknown':284,'headerArchiveCopy.externalBridgeExactCopyUnknown':284}
assert len([r for r in proposal if r[4].startswith('headerLog.')])==16
for rr in delta.values():
    rr.sort();assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
left=dict(p['offsetNamespaces']);left['header2Outside']-=284;left['modelHeaderOutside']-=284;left['extracted']-=568
ledger=dict(p,through=2614,priorLedgerSHA256=digest(prior),counts=dict(counts),extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2613/ledger.json':digest(prior),'Header2/ModelHeader sparse overlay through EXP2613':digest(enc(spent))}
pins.update({f'EXP{n}/{m}.json.xz':h for n in (2584,2585,2586,2591,2592) for m,h in (
('original',{"2584":"708bcf0572efcf52d6243c5472943d42caf5d4b24e3664005efe4b8ac81ab849","2585":"c04891dc975606cf1566160a5d7a3c1ab6b9535ffa1351197e9e6b5aa27f827b","2586":"874a7df4456be8f044a628026b785cd793894c76459fcd774f8ace117347d841","2591":"1c1f9b81502c55ca6428670454c3efb3a839fcd1f0b7cc9977dff20142df2982","2592":"2c4e113bb55e5041a5b1485f068389c30bff43ee1e081d19893cba3a796fd2d1"}[str(n)]),
('net',{"2584":"34dbc95e08934710fd93e53504aad441e33b96bb7a2cf6e8faa2cf2737a63a74","2585":"77b2629ccbd36307352361a79e0b0ba0f8a1b8143407a8dff8d935a24ea6f9d8","2586":"332ca2d5e07305ab6160ed568b5295a30d87c8783aa7fdcaff839aec3c664e6c","2591":"b53ad31cef35db08129f446b641d423a85851b5b9d1801c6e39a18d6c18c936f","2592":"72ab732184b8849806b2af446d3baa44e21b25913d3db37c1f84b10752eec51d"}[str(n)]))})
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
