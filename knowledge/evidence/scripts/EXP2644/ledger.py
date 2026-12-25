"""Audit bounded metadata suffix strings and zero bands between document pairs."""
import sys,json,lzma,base64,collections,subprocess
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
def enc(x):return json.dumps(x,separators=(',',':')).encode()
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    P=[base64.b64decode(v)for v in d['proofs']]
    scope=base64.b64decode(d['scope'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2643/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'windows.json.xz').read_bytes()
    source=(S/'EXP2112/rank.py').read_text();p0=S/'EXP2112/rank.py'
    assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
    source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='Header2':")
    assert source.count("2093)\ndef new_delta")==1
    source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
    ctx={'__name__':'__main__'};argv=sys.argv;sys.argv=['rank',str(S),'scope']
    try:exec(compile(source[:source.index("totals=Counter(")],str(p0),'exec'),ctx)
    finally:sys.argv=argv
    rank=ctx['raw'];assert digest(enc(rank))=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'
    keys={(h,i)for h,i,*_ in rank};spent=collections.defaultdict(list);count=nb=0
    def add(h,i,a,z,k):
        global count,nb
        count+=1;nb+=z-a
        if(h,i)in keys:spent[h,i].append([a,z,k])
    for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
        for h,i,a,z,k,*_ in json.loads((S/f'EXP{n}/proposal.json').read_bytes()):add(h,i,a,z,k)
    previous=None
    for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,*range(2547,2644)):
        raw=(S/f'EXP{n}/ledger.json').read_bytes();d=json.loads(raw)
        assert d['through']==n and(previous is None or d['priorLedgerSHA256']==previous);previous=digest(raw)
        for h,i,j,rr in d['extractedDelta']:
            assert j is None
            for a,z,k,*_ in rr:add(h,i,a,z,k)
    assert count==34159 and nb==304293 and previous==digest(prior)
    remaining=[]
    for h,i,c,a,z,l,r,n,k in rank:
        cur=a;left=l
        for x,y,k0 in sorted(q for q in spent[h,i]if a<=q[0]<z):
            assert cur<=x<y<=z
            if cur<x:remaining.append([h,i,c,cur,x,left,k0,n])
            cur=y;left=k0
        if cur<z:remaining.append([h,i,c,cur,z,left,r,n])
    assert sum(q[4]-q[3]for q in remaining)==36758 and digest(enc(remaining))=='c54bbad23f7c5b28443f7ae08c1257c036b2f139f8fee58caa84079506bc265c'
    J=collections.defaultdict(list)
    for h,i,c,n,hs,s,hi,z,kind,fields,w in json.loads(lzma.decompress(P[0]))['rows']:J[h,i].extend((a,b)for a,b,k in fields)
    selected=[q for q in remaining if any(q[3]<v and u<q[4]for u,v in J[q[0],q[1]])]
    assert enc(selected)==lzma.decompress(scope)
assert digest(prior)=='d685a2ef539f4b09b68e79b8336c7be01d3fa0b1bf51a82317889742dc83a005'
assert tuple(map(digest,P))==('192562b9175edefd09db933628c64c1f1bf30c66867571df7e4acbc1c8a75751','a9f5342327e0d91b8060ef89eb0708ceb5042830adb5bc5f63cb7fff27dae47a')
assert digest(scope)=='89d0509525bc5357ade0e44f3807f65a557788556ea7d2dda92aa320a2fe6120'
raw=lzma.decompress(scope);assert digest(raw)=='deb37aa2035b49873a6327a431dbf1b3ebdd867655e4abb5e4a204774c0a6c06'
R=json.loads(raw);assert len(R)==5
W=collections.defaultdict(list)
for h,i,c,a,z,l,r,n in R:W[h,i].append((a,z,c,n,l,r))
p=json.loads(prior);assert p['through']==2643 and p['offsetNamespaces']['extracted']==6320404 and p['offsetNamespaces']['header2Outside']==36758
assert sum(p['counts'].values())==1078
O,N=[json.loads(lzma.decompress(b))for b in P]
assert O['counts']=={"adjacentPairs":5,"finalNonempty":0,"finalStrings":5,"inlineNonempty":0,"inlineStrings":13,"maskShiftTests":20,"stringShiftTests":72,"suffixRead":5}
assert N['counts']=={"adjacentPairs":33,"finalNonempty":0,"finalStrings":33,"inlineNonempty":1,"inlineStrings":53,"maskShiftTests":132,"stringShiftTests":344,"suffixRead":33}
assert O['widths']=={'12':2,'16':3}and N['widths']=={'12':10,'16':23}and not O['refused']and not N['refused']
assert not any(r[-1]for r in O['shifted']+N['shifted'])and not any(O['maskShifted'].values())and not any(N['maskShifted'].values())
assert len(O['rows'])==5 and len(N['rows'])==33 and not({r[0]for r in O['rows']}&{r[0]for r in N['rows']})
counts=collections.Counter();delta=collections.defaultdict(list);proposal=[];used=set()
labels={'inline':'headerLongString.intermediateInlineEmptyCString','final':'headerLongString.intermediateFinalEmptyCString','middleZero':'headerLongString.intermediateMiddleZeroBandUnknown','tailZero':'headerLongString.intermediateTailZeroBandUnknown','trailer':'headerLongString.intermediateTrailerPatternUnknown'}
for h,i,c,n,hs,s,hi,z,kind,fields,w in O['rows']:
    last=hi
    for a,b,k in fields:
        assert last<=a<b<=z;last=b
        if k in('inline','final'):assert b-a==4
        covers=[r for r in W[h,i]if r[0]<b and a<r[1]]
        if not covers:
            assert k=='trailer'and kind=='opaque';continue
        assert len(covers)==1
        u,v,cc,nn,l,r=covers[0];assert u<=a<b<=v and(cc,nn)==(c,n)
        used.add((h,i,u,v));label=labels[k];counts[label]+=b-a;delta[h,i].append([a,b,label,2644,'plain']);proposal.append([h,i,a,b,label,'outside',[s,hi,z,hs]])
assert len(used)==5 and len(proposal)==45
assert counts=={'headerLongString.intermediateInlineEmptyCString':52,'headerLongString.intermediateFinalEmptyCString':20,'headerLongString.intermediateMiddleZeroBandUnknown':60,'headerLongString.intermediateTailZeroBandUnknown':21,'headerLongString.intermediateTrailerPatternUnknown':3}
left=dict(p['offsetNamespaces']);left['header2Outside']-=156;left['extracted']-=156
priorBytes=dict(p['priorOverlayMappedBytes']);priorBytes['Header2']+=1078
ledger=dict(p,through=2644,priorLedgerSHA256=digest(prior),priorOverlaySpanCount=p['priorOverlaySpanCount']+24,priorOverlayMappedBytes=priorBytes,counts=dict(counts),extractedDelta=[[h,i,None,sorted(rr)]for(h,i),rr in sorted(delta.items())],offsetNamespaces=left)
pins={'EXP2643/ledger.json':digest(prior),'windows.json.xz':digest(scope),'EXP2643/original.json.xz':'88cb258e50134f87aeecc40256143caa37feb91d11879059d5f3b1cf9fce6b3a','EXP2643/net.json.xz':'80fcd15c73e670f480d3443a0093d7e6e4a404fb7be4f38aff21aadc34ac76f3','Header2 remaining rank through EXP2643':'c54bbad23f7c5b28443f7ae08c1257c036b2f139f8fee58caa84079506bc265c'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
