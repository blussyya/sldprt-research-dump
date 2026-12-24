"""Audit the opaque string spans against the two checked CusProps layers."""
from collections import defaultdict,Counter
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
    p0,p1=[json.loads(lzma.decompress(base64.b64decode(d[k])))['ledger']for k in('priorNames','priorOrdinals')]
    raw0,raw1=[json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'for p in(p0,p1)]
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts']}
else:
    D=Path(sys.argv[2])
    raw0=(S/'EXP2534/ledger.json').read_bytes()
    raw1=(S/'EXP2535/ledger.json').read_bytes()
    p0,p1=json.loads(raw0),json.loads(raw1)
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert digest(raw0)=='8ed4d652a380de0843930b633b6f723502c54303e2cce2ab6cd6719f301c268f'
assert digest(raw1)=='e0359c827803fc8e8a005c7d430b616a82a4c82a9c7b74b661d44a247d3755b5'
assert p0['through']==2534 and p1['through']==2535 and p1['priorLedgerSHA256']==digest(raw0)
assert O['counts']==dict(checkedIntervals=389,countedFrames=1167,emptyFrames=2,framingScanned=438,intervals=454,massClassSkipped=16,matchingStreams=28)
assert N['counts']==dict(checkedIntervals=966,countedFrames=2898,emptyFrames=6,framingScanned=1144,intervals=1187,massClassSkipped=43,matchingStreams=45)
assert not any(O['shifted'].values())
if 'shifted'in N:assert not any(N['shifted'].values())
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
cu=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
assert digest(json.dumps(cu,separators=(',',':')).encode())==p0['cusPropsRankSHA256']==p1['cusPropsRankSHA256']=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
R={}
for h,i,c,a,z,l,r,n,k in cu:
    assert k=='CusProps' and a==0 and z==n and (l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==163 and sum(n for c,n in R.values())==102540
names={}
for h,i,j,rr in p0['extractedDelta']:
    assert j is None and (h,i) not in names
    c,n=R[h,i]
    assert all(0<=a<z<=n for a,z,k,*_ in rr)
    assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    names[h,i]=rr
assert set(names)==set(R) and sum(len(rr)for rr in names.values())==1823
assert sum(z-a for rr in names.values()for a,z,*_ in rr)==33328
ordinals={};fences={}
for h,i,j,rr in p1['extractedDelta']:
    assert j is None and (h,i)not in ordinals
    c,n=R[h,i]
    assert all(0<=a<z<=n for a,z,k,*_ in rr)
    assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    assert all(not(a<v and u<z)for a,z,k,*_ in rr for u,v,*_ in names[h,i])
    ordinals[h,i]=rr
    words=sorted(a for a,z,k,*_ in rr if k=='cusProps.checkedPropertyOrdinalLE32')
    nends={a:z for a,z,k,*_ in names[h,i]if k=='cusProps.exactUserDefinedPropertyNameCString'}
    for a,nextA in zip(words,words[1:]):
        assert a+8 in nends and nextA+8 in nends
        lo=nends[a+8];hi=nextA
        assert lo<=hi
        fences[h,i,lo,hi]=(c,n)
assert len(ordinals)==28 and len(fences)==454 and sum(len(rr)for rr in ordinals.values())==510
assert sum(z-a for rr in ordinals.values()for a,z,*_ in rr)==1984
delta=defaultdict(list);rows=[];counts=Counter();seen=set()
for h,i,c,n,hsh,lo,hi,kind,fields in O['rows']:
    assert (h,i,lo,hi)not in seen and fences[h,i,lo,hi]==(c,n)
    seen.add((h,i,lo,hi))
    assert kind in ('shortBridge','literalBridge')and len(fields)==3
    (a0,z0,k0),(a1,z1,k1),(a2,z2,k2)=fields
    assert a0==lo+4 and a1==z0 and z2==hi and (a2-z1)==(18 if kind=='shortBridge'else 43)
    for a,z,k in fields:
        assert lo<=a<z<=hi and k=='cusProps.boundedOpaqueUnicodeCString'
        for layer in(names,ordinals,delta):
            assert not any(a<v and u<z for u,v,*_ in layer[h,i])
        delta[h,i].append([a,z,k,2536,'plain'])
        rows.append([h,i,a,z,k,'outside',[lo,hi],kind])
        counts[k]+=z-a
assert len(rows)==1167 and len(seen)==389 and sum(counts.values())==16490
for rr in delta.values():
    rr.sort();assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
left=dict(p1['offsetNamespaces'])
assert left['extracted']==6533660 and left['cusPropsOutside']==67228
left['extracted']-=16490;left['cusPropsOutside']-=16490
ledger=dict(through=2536,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p1[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(raw1),counts=dict(counts),
            priorOverlayMappedBytes=p1['priorOverlayMappedBytes']|{'CusProps':35312},
            priorOverlaySpanCount=9310)
pins={'EXP2534/ledger.json':digest(raw0),'EXP2535/ledger.json':digest(raw1),
      'EXP2534/original.json.xz':'5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8',
      'EXP2534/net.json.xz':'8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da',
      'EXP2535/original.json.xz':'75904fab6fabe39bd6cb588f1471a33054410cec3fc8757a9668537229843ce3',
      'EXP2535/net.json.xz':'77c27e45bb659c766341d4e97d7b76f7d0ddc6a9e0a00d0b4f659700dd226062'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
