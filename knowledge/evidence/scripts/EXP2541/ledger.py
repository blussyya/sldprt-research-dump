"""Audit the checked child-presence words and leading opaque string frames."""
from collections import Counter,defaultdict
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
    previous=[json.loads(lzma.decompress(base64.b64decode(d[str(n)])))['ledger']for n in range(2534,2541)]
    raw=[json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'for p in previous]
    listRaw=base64.b64decode(d['listProof'])
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts']}
else:
    D=Path(sys.argv[2])
    raw=[(S/f'EXP{n}/ledger.json').read_bytes()for n in range(2534,2541)]
    previous=[json.loads(x)for x in raw]
    listRaw=(S/'EXP2539/original.json.xz').read_bytes()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert[digest(x)for x in raw]==[
    '8ed4d652a380de0843930b633b6f723502c54303e2cce2ab6cd6719f301c268f',
    'e0359c827803fc8e8a005c7d430b616a82a4c82a9c7b74b661d44a247d3755b5',
    '2aab55761b28e7e59a831d01e95b8c24e1ed2d948c6c184ee0063a511a7c7686',
    '0538bdc3b13783fd6344c2e2da8b9f64656974194c078f51551b960ca67f84f4',
    'daee94f95476b99ce3cce00500ec9b18e231d3d31adad1be2734e77fbb6f598a',
    'ddf0480aeb067d1fc8369db812d472dff78c3188e13ffb30c5793c54e168dd9f',
    '84e4987d601a475fa3631e9dc99cb26a5a286b948a28d01a8eda2211d608f208']
assert[p['through']for p in previous]==list(range(2534,2541))
assert all(previous[j]['priorLedgerSHA256']==digest(raw[j-1])for j in range(1,7))
assert digest(listRaw)=='5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'
L=json.loads(lzma.decompress(listRaw))
assert O['counts']==dict(bridgeOneChild=113,bridgeSlots=522,firstOneChild=18,firstSlots=52,firstZeroChild=27,matchingStreams=44,unassignedBridgeChild=409)
assert N['counts']==dict(bridgeOneChild=105,bridgeSlots=1138,firstOneChild=16,firstSlots=91,firstZeroChild=53,matchingStreams=74,unassignedBridgeChild=1033)
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
cu=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rank=digest(json.dumps(cu,separators=(',',':')).encode())
assert rank=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'and all(p['cusPropsRankSHA256']==rank for p in previous)
R={}
for h,i,c,a,z,l,r,n,k in cu:
    assert k=='CusProps'and a==0 and z==n and(l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==163 and sum(n for c,n in R.values())==102540
layers=[]
for p,expectedCount,expectedBytes in zip(previous,(1823,510,1167,81,476,70,565),(33328,1984,16490,2050,952,360,8018)):
    layer={}
    for h,i,j,rr in p['extractedDelta']:
        assert j is None and(h,i)not in layer
        c,n=R[h,i]
        assert all(0<=a<z<=n for a,z,k,*_ in rr)
        assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
        assert all(not(a<v and u<z)for a,z,k,*_ in rr for old in layers for u,v,*_ in old.get((h,i),[]))
        layer[h,i]=rr
    assert sum(len(rr)for rr in layer.values())==expectedCount
    assert sum(z-a for rr in layer.values()for a,z,*_ in rr)==expectedBytes
    layers.append(layer)
names,ordinals,strings,terminal,aliases,lists,expanded=layers
fences={}
for h,i,c,kind,head,at,bound,count,starts,vals,fields in L['groupRows']:
    if not starts:continue
    f=starts[0]-8
    assert(h,i,f)not in fences
    fences[h,i,f]=(kind,head,at)
delta=defaultdict(list);rows=[];counts=Counter()
for h,i,c,n,hsh,where,lo,hi,kind,typ,fields in O['rows']:
    assert R[h,i]==(c,n)
    a,z,k=fields[0]
    assert k=='cusProps.advancedPropertyChildPresenceLE16'and z-a==2
    if where=='first':
        assert a==lo and fences[h,i,hi][0]==kind
        _,head,at=fences[h,i,hi]
        if kind=='literal':
            assert any(x==at+2 and y==a and k0=='cusProps.literalClassDeclaration'for x,y,k0,*_ in names[h,i])
        else:
            assert head+10==a and any(x==head+8 and y==a and k0=='cusProps.advancedPropertyLocalClassTagLE16'for x,y,k0,*_ in lists[h,i])
        if typ=='zero':assert len(fields)==1 and z==hi
        else:
            assert fields[-1][1]==hi and fields[-1][2]=='cusProps.boundedLeadingOpaqueUnicodeCString'
            if typ=='directShortChild':assert fields[1]==[z,z+2,'cusProps.stringElementLocalClassTagLE16']and fields[-1][0]==z+2
            else:assert typ=='literalChild'and any(x==z and y==fields[-1][0]and k0=='cusProps.literalClassDeclaration'for x,y,k0,*_ in names[h,i])
    else:
        assert where=='bridge'and len(fields)==1 and lo<=a<z<=hi
        assert any(x==a-2 and y==a and k0=='cusProps.advancedPropertyLocalClassTagLE16'for old in(aliases,expanded)for x,y,k0,*_ in old.get((h,i),[]))
        if typ=='literalChild':assert any(x==z and k0=='cusProps.literalClassDeclaration'for x,y,k0,*_ in names[h,i])
        else:assert typ=='directShortChild'and any(x==z and y==z+2 and k0=='cusProps.stringElementLocalClassTagLE16'for old in(aliases,expanded)for x,y,k0,*_ in old.get((h,i),[]))
    for a,z,k in fields:
        assert lo<=a<z<=hi and not any(a<v and u<z for old in layers+[delta]for u,v,*_ in old.get((h,i),[]))
        counts[k]+=z-a
        delta[h,i].append([a,z,k,2541,'plain'])
        rows.append([h,i,a,z,k,'outside',[lo,hi],where,typ])
assert len(rows)==177 and counts=={'cusProps.advancedPropertyChildPresenceLE16':316,'cusProps.boundedLeadingOpaqueUnicodeCString':740,'cusProps.stringElementLocalClassTagLE16':2}
for rr in delta.values():
    rr.sort();assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
p=previous[-1];left=dict(p['offsetNamespaces'])
assert left['extracted']==6505790 and left['cusPropsOutside']==39358
left['extracted']-=1058;left['cusPropsOutside']-=1058
ledger=dict(through=2541,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(raw[-1]),counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':63182},
            priorOverlaySpanCount=11669)
pins={f'EXP{n}/ledger.json':digest(x)for n,x in zip(range(2534,2541),raw)}
for n,x in zip((2534,2536,2539,2540),O['priorProofSHA256']):pins[f'EXP{n}/original.json.xz']=x
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
