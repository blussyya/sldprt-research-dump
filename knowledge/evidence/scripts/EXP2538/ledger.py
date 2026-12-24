"""Audit local class-tag assignments against the checked CusProps intervals."""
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
    previous=[json.loads(lzma.decompress(base64.b64decode(d[k])))['ledger']for k in('priorNames','priorOrdinals','priorStrings','priorTerminal')]
    raw=[json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'for p in previous]
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts']}
else:
    D=Path(sys.argv[2])
    raw=[(S/f'EXP{n}/ledger.json').read_bytes()for n in(2534,2535,2536,2537)]
    previous=[json.loads(x)for x in raw]
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert[digest(x)for x in raw]==[
    '8ed4d652a380de0843930b633b6f723502c54303e2cce2ab6cd6719f301c268f',
    'e0359c827803fc8e8a005c7d430b616a82a4c82a9c7b74b661d44a247d3755b5',
    '2aab55761b28e7e59a831d01e95b8c24e1ed2d948c6c184ee0063a511a7c7686',
    '0538bdc3b13783fd6344c2e2da8b9f64656974194c078f51551b960ca67f84f4']
assert[p['through']for p in previous]==[2534,2535,2536,2537]
assert all(previous[j]['priorLedgerSHA256']==digest(raw[j-1])for j in(1,2,3))
assert O['counts']==dict(advancedTag=389,advancedTagLiteralBridge=13,advancedTagShortBridge=376,bridges=389,immediateChildArchives=15,immediateChildTag=87,matchingStreams=28,rootSequence=28,unassignedChildTag=289)
assert N['counts']==dict(advancedTag=966,advancedTagLiteralBridge=42,advancedTagShortBridge=924,bridges=966,immediateChildArchives=2,immediateChildTag=30,matchingStreams=45,rootSequence=45,unassignedChildTag=894)
assert not O['refused']and not any(O['shifted'].values())
if 'shifted'in N:assert not N['refused']and not any(N['shifted'].values())
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
cu=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
rank=digest(json.dumps(cu,separators=(',',':')).encode())
assert rank=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'and all(p['cusPropsRankSHA256']==rank for p in previous)
R={}
for h,i,c,a,z,l,r,n,k in cu:
    assert k=='CusProps' and a==0 and z==n and (l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==163 and sum(n for c,n in R.values())==102540
layers=[]
for p,expectedCount,expectedBytes in zip(previous,(1823,510,1167,81),(33328,1984,16490,2050)):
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
names,ordinals,strings,terminal=layers
delta=defaultdict(list);rows=[];counts=Counter();seen=set()
for h,i,c,n,hsh,lo,hi,q,kind,sequence,immediate,fields in O['rows']:
    assert (h,i,lo,hi)not in seen and R[h,i]==(c,n)
    seen.add((h,i,lo,hi))
    assert all(any(a==u and z==v and k0=='cusProps.literalClassDeclaration'for u,v,k0,*_ in names[h,i])for a,z,k in sequence)
    assert kind in ('literalBridge','shortBridge')
    frames=[(a,z)for a,z,k,*_ in strings[h,i]if lo<=a<z<=hi]
    assert len(frames)==3 and frames[1][1]==q and frames[2][0]==q+(18 if kind=='shortBridge'else 43)
    expected=[[q+12,q+14,'cusProps.advancedPropertyLocalClassTagLE16']]
    if immediate and kind=='shortBridge':
        expected.append([q+16,q+18,'cusProps.stringElementLocalClassTagLE16'])
    assert fields==expected
    for a,z,k in fields:
        assert lo<=a<z<=hi and not any(a<v and u<z for old in layers+[delta]for u,v,*_ in old.get((h,i),[]))
        counts[k]+=z-a
        delta[h,i].append([a,z,k,2538,'plain'])
        rows.append([h,i,a,z,k,'outside',[lo,hi],kind])
assert len(seen)==389 and len(rows)==476 and counts=={'cusProps.advancedPropertyLocalClassTagLE16':778,'cusProps.stringElementLocalClassTagLE16':174}
for rr in delta.values():
    rr.sort();assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
p=previous[-1];left=dict(p['offsetNamespaces'])
assert left['extracted']==6515120 and left['cusPropsOutside']==48688
left['extracted']-=952;left['cusPropsOutside']-=952
ledger=dict(through=2538,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(raw[-1]),counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':53852},
            priorOverlaySpanCount=10558)
pins={f'EXP{n}/ledger.json':digest(x)for n,x in zip((2534,2535,2536,2537),raw)}
for n,x in zip((2534,2535,2536),O['priorProofSHA256']):pins[f'EXP{n}/original.json.xz']=x
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
