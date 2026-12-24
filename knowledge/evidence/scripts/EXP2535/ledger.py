"""Audit the new ordinal fields against the disjoint CusProps atlas."""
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
    prior=json.loads(lzma.decompress(base64.b64decode(d['prior'])))['ledger']
    priorRaw=json.dumps(prior,sort_keys=True,separators=(',',':')).encode()+b'\n'
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts']}
else:
    D=Path(sys.argv[2])
    priorRaw=(S/'EXP2534/ledger.json').read_bytes()
    prior=json.loads(priorRaw)
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
assert digest(priorRaw)=='8ed4d652a380de0843930b633b6f723502c54303e2cce2ab6cd6719f301c268f'
assert prior['through']==2534
assert O['priorProofSHA256']=='5593c134116353299b30a4fc5059a085ad2cb15547f30343a51fb182380d6ef8'
assert O['counts']==dict(accepted=28,classGuard=29,completeNontrivial=29,completeZeroBased=36,listArchives=45,matchingStreams=163,ordinalFields=482,withNames=45)
assert N['counts']==dict(accepted=45,classGuard=46,completeNontrivial=46,completeZeroBased=55,listArchives=88,matchingStreams=350,ordinalFields=1232,withNames=79)
assert not any(O['shifted'].values())
if 'shifted'in N:assert not any(N['shifted'].values())
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
cu=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
assert digest(json.dumps(cu,separators=(',',':')).encode())==prior['cusPropsRankSHA256']=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
R={}
for h,i,c,a,z,l,r,n,k in cu:
    assert k=='CusProps' and a==0 and z==n and (l,r)==('<start>','<end>')
    R[h,i]=(c,n)
assert len(R)==163 and sum(n for c,n in R.values())==102540
old={}
for h,i,j,rr in prior['extractedDelta']:
    assert j is None and (h,i)not in old
    c,n=R[h,i]
    assert all(0<=a<z<=n and k.startswith('cusProps.')for a,z,k,*_ in rr)
    assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    old[h,i]=rr
assert set(old)==set(R) and sum(len(rr)for rr in old.values())==1823
assert sum(z-a for rr in old.values()for a,z,*_ in rr)==33328
delta={};rows=[];counts=Counter()
for h,i,c,n,streamSha,listAt,begin,bound,count,starts,fields in O['rows']:
    assert (h,i)not in delta and R[h,i]==(c,n)
    assert count>=2 and len(starts)==count and len(fields)==count+1
    assert fields==sorted([[begin,begin+2,'cusProps.checkedAdvancedPropertyCountLE16']]+[[a-8,a-4,'cusProps.checkedPropertyOrdinalLE32']for a in starts])
    assert all(0<=listAt<begin<=a<z<=bound<=n for a,z,k in fields)
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    rr=old[h,i]
    assert any(a==listAt and z==begin and k=='cusProps.literalClassDeclaration'for a,z,k,*_ in rr)
    for start in starts:
        assert any(a==start and k=='cusProps.exactUserDefinedPropertyNameCString'for a,z,k,*_ in rr)
    delta[h,i]=[]
    for a,z,k in fields:
        assert not any(a<v and u<z for u,v,*_ in rr)
        counts[k]+=z-a
        delta[h,i].append([a,z,k,2535,'plain'])
        rows.append([h,i,a,z,k,'outside',[0,n]])
assert len(delta)==28 and len(rows)==510 and counts=={'cusProps.checkedAdvancedPropertyCountLE16':56,'cusProps.checkedPropertyOrdinalLE32':1928}
left=dict(prior['offsetNamespaces'])
assert left['extracted']==6535644 and left['cusPropsOutside']==69212
left['extracted']-=1984;left['cusPropsOutside']-=1984
ledger=dict(through=2535,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:prior[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(priorRaw),counts=dict(counts),
            priorOverlayMappedBytes=prior['priorOverlayMappedBytes']|{'CusProps':33328},
            priorOverlaySpanCount=8800)
pins={'EXP2534/ledger.json':digest(priorRaw),'EXP2534/original.json.xz':O['priorProofSHA256'],
      'EXP2534/net.json.xz':'8b83faf62cbf9b69a7cfe1ca0005f74ac03662465841a8b7e35c6b3311cbd2da'}
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
