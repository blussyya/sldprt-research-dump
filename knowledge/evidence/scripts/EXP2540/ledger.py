"""Audit the newly bounded strings and class words against the CusProps atlas."""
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
    previous=[json.loads(lzma.decompress(base64.b64decode(d[k])))['ledger']for k in('priorNames','priorOrdinals','priorStrings','priorTerminal','priorAliases','priorLists')]
    raw=[json.dumps(p,sort_keys=True,separators=(',',':')).encode()+b'\n'for p in previous]
    listRaw=base64.b64decode(d['listProof'])
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N={'counts':d['netCounts']}
else:
    D=Path(sys.argv[2])
    raw=[(S/f'EXP{n}/ledger.json').read_bytes()for n in range(2534,2540)]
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
    'ddf0480aeb067d1fc8369db812d472dff78c3188e13ffb30c5793c54e168dd9f']
assert[p['through']for p in previous]==list(range(2534,2540))
assert all(previous[j]['priorLedgerSHA256']==digest(raw[j-1])for j in range(1,6))
assert digest(listRaw)=='5a063411e1e8cee76b815a359929a9520503a6905651eb183954d6b6091bd578'
L=json.loads(lzma.decompress(listRaw))
assert O['counts']==dict(acceptedTerminal=36,acceptedThreeFrames=522,excludedLiteralClass=24,existingTerminal=27,existingThreeFrames=389,groups=52,intervals=656,matchingStreams=44,newStringElementTag=6,newTerminal=9,newThreeFrames=133,terminalGroups=52)
assert N['counts']==dict(acceptedTerminal=54,acceptedThreeFrames=1138,excludedLiteralClass=61,existingTerminal=40,existingThreeFrames=966,groups=91,intervals=1563,matchingStreams=74,newStringElementTag=20,newTerminal=14,newThreeFrames=172,terminalGroups=91)
assert not any(O['shifted'].values())
if 'shifted'in N:assert not any(N['shifted'].values())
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
for p,expectedCount,expectedBytes in zip(previous,(1823,510,1167,81,476,70),(33328,1984,16490,2050,952,360)):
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
names,ordinals,strings,terminal,aliases,lists=layers
fences={}
for h,i,c,kind,head,at,bound,count,starts,vals,fields in L['groupRows']:
    nends={a:z for old in(names,lists)for a,z,k,*_ in old.get((h,i),[])if k in('cusProps.exactUserDefinedPropertyNameCString','cusProps.exactConfigurationPropertyNameCString')}
    assert len(starts)==count and all(a in nends for a in starts)
    for a,b0 in zip(starts,starts[1:]):
        lo=nends[a];hi=b0-8
        assert (h,i,lo,hi)not in fences
        fences[h,i,lo,hi]=(kind,'interval')
    lo=nends[starts[-1]]
    assert (h,i,lo,bound)not in fences
    fences[h,i,lo,bound]=(kind,'terminal')
assert len(fences)==656+52
delta=defaultdict(list);rows=[];counts=Counter();seen=set()
for h,i,c,n,hsh,kind,lo,hi,form,fields in O['rows']:
    assert(h,i,lo,hi)not in seen and R[h,i]==(c,n)
    seen.add((h,i,lo,hi))
    isBridge=form in('shortBridge','literalBridge')
    assert fences[h,i,lo,hi]==(kind,'interval'if isBridge else 'terminal')
    if isBridge:
        fr=[(a,z)for a,z,k in fields if k=='cusProps.boundedOpaqueUnicodeCString']
        assert len(fr)==3
        (a0,z0),(a1,z1),(a2,z2)=fr
        assert a0==lo+4 and a1==z0 and z2==hi and a2-z1==(18 if form=='shortBridge'else 43)
        assert [z1+12,z1+14,'cusProps.advancedPropertyLocalClassTagLE16']in fields
        if len(fields)==5:assert [z1+16,z1+18,'cusProps.stringElementLocalClassTagLE16']in fields
        else:assert len(fields)==4
    else:
        assert len(fields)==3
        (a0,z0,k0),(a1,z1,k1),(a2,z2,k2)=fields
        assert k0==k1=='cusProps.boundedFinalOpaqueUnicodeCString'and k2=='cusProps.boundedTerminalEnvelopeUnknown'
        assert a0==lo+4 and a1==z0 and a2==z1 and z2==hi and z2-a2=={'shortList':12,'literalCutList':14,'eof':22}[form]
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    for a,z,k in fields:
        assert lo<=a<z<=hi and not any(a<v and u<z for old in layers+[delta]for u,v,*_ in old.get((h,i),[]))
        delta[h,i].append([a,z,k,2540,'plain'])
        rows.append([h,i,a,z,k,'outside',[lo,hi],form])
        counts[k]+=z-a
assert len(seen)==142 and len(rows)==565
assert counts=={'cusProps.advancedPropertyLocalClassTagLE16':266,'cusProps.boundedFinalOpaqueUnicodeCString':352,'cusProps.boundedOpaqueUnicodeCString':7278,'cusProps.boundedTerminalEnvelopeUnknown':110,'cusProps.stringElementLocalClassTagLE16':12}
for rr in delta.values():
    rr.sort();assert all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
p=previous[-1];left=dict(p['offsetNamespaces'])
assert left['extracted']==6513808 and left['cusPropsOutside']==47376
left['extracted']-=8018;left['cusPropsOutside']-=8018
ledger=dict(through=2540,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256')},
            priorLedgerSHA256=digest(raw[-1]),counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':55164},
            priorOverlaySpanCount=11104)
pins={f'EXP{n}/ledger.json':digest(x)for n,x in zip(range(2534,2540),raw)}
for n,x in zip((2534,2536,2537,2539),O['priorProofSHA256']):pins[f'EXP{n}/original.json.xz']=x
print(json.dumps(dict(ledger=ledger,proposal=sorted(rows),pins=pins),sort_keys=True,separators=(',',':')))
