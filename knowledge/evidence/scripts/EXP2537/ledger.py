"""Audit final CusProps frames against the prior three mapped layers."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import base64
import json
import lzma
import subprocess
import sys

S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    previous=[json.loads(lzma.decompress(base64.b64decode(d[k])))['ledger']for k in('priorNames','priorOrdinals','priorStrings')]
    raw=[json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'for p in previous]
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts']}
else:
    D=Path(sys.argv[2])
    raw=[(S/f'EXP{n}/ledger.json').read_bytes()for n in(2534,2535,2536)]
    previous=[json.loads(x)for x in raw]
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert [digest(x)for x in raw]==[
    '8ed4d652a380de0843930b633b6f723502c54303e2cce2ab6cd6719f301c268f',
    'e0359c827803fc8e8a005c7d430b616a82a4c82a9c7b74b661d44a247d3755b5',
    '2aab55761b28e7e59a831d01e95b8c24e1ed2d948c6c184ee0063a511a7c7686']
assert [p['through']for p in previous]==[2534,2535,2536]
assert all(previous[j]['priorLedgerSHA256']==digest(raw[j-1])for j in(1,2))
assert O['counts']==dict(accepted=27,boundedTwoFrames=28,countedFrames=54,emptyFrames=0,matchingStreams=28,priorBridgePrefix=27)
assert N['counts']==dict(accepted=40,boundedTwoFrames=43,countedFrames=80,emptyFrames=4,matchingStreams=45,priorBridgePrefix=42)
assert not any(O['shifted'].values())
if 'shifted'in N:assert not any(N['shifted'].values())
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
cu=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rank=digest(json.dumps(cu,separators=(',',':')).encode())
assert rank=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5' and all(p['cusPropsRankSHA256']==rank for p in previous)
R={}
for h,i,c,a,z,l,r,n,k in cu:
    assert k=='CusProps' and a==0 and z==n and (l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==163 and sum(n for c,n in R.values())==102540
layers=[]
for p,expectedCount,expectedBytes in zip(previous,(1823,510,1167),(33328,1984,16490)):
    layer={}
    for h,i,j,rr in p['extractedDelta']:
        assert j is None and (h,i)not in layer
        c,n=R[h,i]
        assert all(0<=a<z<=n for a,z,k,*_ in rr)
        assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
        assert all(not(a<v and u<z)for a,z,k,*_ in rr for old in layers for u,v,*_ in old.get((h,i),[]))
        layer[h,i]=rr
    assert sum(len(rr)for rr in layer.values())==expectedCount
    assert sum(z-a for rr in layer.values()for a,z,*_ in rr)==expectedBytes
    layers.append(layer)
names,ordinals,strings=layers
delta={};rows=[];counts=Counter()
for h,i,c,n,sha,lo,hi,kind,source,fields in O['rows']:
    assert (h,i)not in delta and R[h,i]==(c,n)
    last=max(a for a,z,k,*_ in ordinals[h,i]if k=='cusProps.checkedPropertyOrdinalLE32')
    assert any(a==last+8 and z==lo and k=='cusProps.exactUserDefinedPropertyNameCString'for a,z,k,*_ in names[h,i])
    if kind=='eof':assert hi==n
    else:assert kind=='literalCutList'and any(a==hi and k=='cusProps.literalClassDeclaration'for a,z,k,*_ in names[h,i])
    assert any(z==source and k=='cusProps.boundedOpaqueUnicodeCString'for a,z,k,*_ in strings[h,i])
    assert len(fields)==3
    (a0,z0,k0),(a1,z1,k1),(a2,z2,k2)=fields
    assert k0==k1=='cusProps.boundedFinalOpaqueUnicodeCString' and k2=='cusProps.boundedTerminalEnvelopeUnknown'
    assert a0==lo+4 and a1==z0 and a2==z1 and z2==hi and z2-a2==(22 if kind=='eof'else 14)
    delta[h,i]=[]
    for a,z,k in fields:
        assert lo<=a<z<=hi and not any(a<v and u<z for old in layers for u,v,*_ in old.get((h,i),[]))
        delta[h,i].append([a,z,k,2537,'plain'])
        rows.append([h,i,a,z,k,'outside',[lo,hi],kind])
        counts[k]+=z-a
assert len(delta)==27 and len(rows)==81 and counts=={'cusProps.boundedFinalOpaqueUnicodeCString':1584,'cusProps.boundedTerminalEnvelopeUnknown':466}
p=previous[-1];left=dict(p['offsetNamespaces'])
assert left['extracted']==6517170 and left['cusPropsOutside']==50738
left['extracted']-=2050;left['cusPropsOutside']-=2050
ledger=dict(through=2537,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(raw[-1]),counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':51802},
            priorOverlaySpanCount=10477)
pins={f'EXP{n}/ledger.json':digest(x)for n,x in zip((2534,2535,2536),raw)}
for n,x in zip((2534,2535,2536),O['priorProofSHA256']):pins[f'EXP{n}/original.json.xz']=x
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
