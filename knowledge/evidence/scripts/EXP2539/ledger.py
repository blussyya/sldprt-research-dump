"""Audit the additional configuration names and checked property-list counts."""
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
    previous=[json.loads(lzma.decompress(base64.b64decode(d[k])))['ledger']for k in('priorNames','priorOrdinals','priorStrings','priorTerminal','priorAliases')]
    raw=[json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'for p in previous]
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts'],'listCounts':d['netLists']}
else:
    D=Path(sys.argv[2])
    raw=[(S/f'EXP{n}/ledger.json').read_bytes()for n in range(2534,2539)]
    previous=[json.loads(x)for x in raw]
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert[digest(x)for x in raw]==[
    '8ed4d652a380de0843930b633b6f723502c54303e2cce2ab6cd6719f301c268f',
    'e0359c827803fc8e8a005c7d430b616a82a4c82a9c7b74b661d44a247d3755b5',
    '2aab55761b28e7e59a831d01e95b8c24e1ed2d948c6c184ee0063a511a7c7686',
    '0538bdc3b13783fd6344c2e2da8b9f64656974194c078f51551b960ca67f84f4',
    'daee94f95476b99ce3cce00500ec9b18e231d3d31adad1be2734e77fbb6f598a']
assert[p['through']for p in previous]==list(range(2534,2539))
assert all(previous[j]['priorLedgerSHA256']==digest(raw[j-1])for j in range(1,5))
assert O['counts']['additionalConfigName']==22 and O['counts']['priorCountConfirmed']==28
assert N['counts']['additionalConfigName']==120 and N['counts']['priorCountConfirmed']==45
assert O['listCounts']['literalNewCount']==16 and O['listCounts']['shortCountExact']==8
assert N['listCounts']['literalNewCount']==25 and N['listCounts']['shortCountExact']==21
assert all(v==0 for k,v in O['shifted'].items()if not k.startswith('shortCount'))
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
for p,expectedCount,expectedBytes in zip(previous,(1823,510,1167,81,476),(33328,1984,16490,2050,952)):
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
expected=set()
for h,i,c,a,z,ids in O['nameRows']:
    assert R[h,i][0]==c and len(ids)==1
    expected.add((h,i,a,z,'cusProps.exactConfigurationPropertyNameCString'))
assert len(expected)==22
for h,i,c,kind,head,at,bound,count,starts,vals,fields in O['groupRows']:
    assert len(starts)==len(vals)==count
    if kind=='short':
        assert at==head+6 and [head,head+2,'cusProps.objectListLocalClassTagLE16']in fields
        assert [head+4,head+6,'cusProps.advancedListLocalClassTagLE16']in fields and [head+8,head+10,'cusProps.advancedPropertyLocalClassTagLE16']in fields
    for a,z,k in fields:expected.add((h,i,a,z,k))
delta={};rows=[];counts=Counter()
for h,i,c,n,hsh,fields in O['rows']:
    assert (h,i)not in delta and R[h,i]==(c,n)
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    delta[h,i]=[]
    for a,z,k in fields:
        assert (h,i,a,z,k)in expected
        expected.remove((h,i,a,z,k))
        assert 0<=a<z<=n and not any(a<v and u<z for old in layers for u,v,*_ in old.get((h,i),[]))
        delta[h,i].append([a,z,k,2539,'plain'])
        rows.append([h,i,a,z,k,'outside',[0,n]])
        counts[k]+=z-a
assert not expected and len(rows)==70 and len(delta)==16
assert counts=={'cusProps.advancedListLocalClassTagLE16':16,'cusProps.advancedPropertyLocalClassTagLE16':16,'cusProps.checkedPropertyNameSlotCountLE16':48,'cusProps.exactConfigurationPropertyNameCString':264,'cusProps.objectListLocalClassTagLE16':16}
p=previous[-1];left=dict(p['offsetNamespaces'])
assert left['extracted']==6514168 and left['cusPropsOutside']==47736
left['extracted']-=360;left['cusPropsOutside']-=360
ledger=dict(through=2539,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(raw[-1]),counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':54804},
            priorOverlaySpanCount=11034)
pins={f'EXP{n}/ledger.json':digest(x)for n,x in zip(range(2534,2539),raw)}
for n,x in zip((2534,2535),O['priorProofSHA256']):pins[f'EXP{n}/original.json.xz']=x
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
