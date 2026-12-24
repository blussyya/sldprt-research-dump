"""Audit nested XML syntax against current outside ranges."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,subprocess,sys

S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    O=json.loads(lzma.decompress(base64.b64decode(d['original'])))
    N=json.loads(lzma.decompress(base64.b64decode(d['net'])))
    prev={}
    for x in d['groups']:prev.update(json.loads(lzma.decompress(base64.b64decode(x))))
    def get(n):
        if n in(2546,2547,2548):return d['ledger'+str(n)].encode()
        if n in(2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572):
            v=json.loads(lzma.decompress(base64.b64decode(d['ledger'+str(n)+'B64'])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        if n>=2534:
            v=json.loads(lzma.decompress(base64.b64decode(d[str(n)])))['ledger']
            return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
        return prev['ledger'+str(n)].encode()
else:
    D=Path(sys.argv[2]).resolve()
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    def get(n):return (S/f'EXP{n}/ledger.json').read_bytes()
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='ThirdPtySTGStore':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(x[4]-x[3]for x in raw)==946\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
rank=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'original'],timeout=180))['rows']
rankSha=digest(json.dumps(rank,separators=(',',':')).encode())
R={(h,i):(c,a,z,n)for h,i,c,a,z,l,r,n,k in rank}
assert len(R)==2 and all((a,z,n)==(2052,2525,2564)for c,a,z,n in R.values())
assert rankSha=='74d06f2eb440cf89620fe3b5dd36f234d795955f28af54a700ace92288e42bab'
assert O['counts']==dict(attributeCount=32,closed=49,lexParsed=2,negativeControls=8,negativeControlsRejected=8,payloadBytes=946,payloads=2,shiftTests=48,shiftedStarts=0,wrapperBytes=77508,wrappers=49,xmlClosingTagBytes=22,xmlDeclarationBytes=108,xmlGapWhitespaceBytes=4,xmlParsed=2,xmlPrefixes=2,xmlTrailingWhitespaceBytes=0)
assert N['counts']==dict(closed=605,payloadBytes=170,payloads=17,wrapperBytes=949108,wrappers=605,xmlPrefixes=0)
assert not O['refused'] and not N['refused'] and not N['rows']
pins={}
oldCount=0;oldBytes=0
spent=defaultdict(list)
def check(h,i,a,z):
    global oldCount,oldBytes
    if (h,i) in R:spent[h,i].append((a,z))
    assert a<z
    oldCount+=1;oldBytes+=z-a
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    k=f'EXP{n}/proposal.json';b=(S/k).read_bytes();pins[k]=digest(b)
    for h,i,a,z,*_ in json.loads(b):check(h,i,a,z)
previous=None
for n in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431,2509,2512,2513,2517,2518,2519,2520,2521,2522,2523,2524,2525,2526,2527,2528,2529,2530,2531,2532,2533,*range(2534,2545),2546,2547,2548,2549,2550,2551,2552,2553,2554,2555,2556,2557,2558,2559,2560,2561,2562,2563,2564,2565,2566,2567,2568,2569,2570,2571,2572):
    k=f'EXP{n}/ledger.json';b=(S/k).read_bytes()if n<=2431 else get(n);pins[k]=digest(b);p=json.loads(b)
    assert p['through']==n
    if previous is not None:assert p['priorLedgerSHA256']==previous
    previous=pins[k]
    for h,i,j,rr in p['extractedDelta']:
        assert j is None
        for a,z,*_ in rr:check(h,i,a,z)
assert previous=='466927469225c0034c239f335fefbd85ef706d915efbdff3c5bc012c003f50de'
assert oldCount==21262 and oldCount==p['priorOverlaySpanCount']+sum(len(rr)for h,i,j,rr in p['extractedDelta'])
assert oldBytes==sum(p['priorOverlayMappedBytes'].values())+sum(p['counts'].values())
base= S/'EXP2181/delta-and-ledger.json'
pins['EXP2181/delta-and-ledger.json']=digest(base.read_bytes())
for h,i,j,rr in json.loads(base.read_bytes())['delta']:
    assert (h,i)not in R
assert rankSha==p['thirdPtySTGStoreRankSHA256']
delta=defaultdict(list);proposal=[];counts=Counter()
for h,c,i,sha,chunks,parsed,fields in O['rows']:
    assert R[h,i]==(c,2052,2525,2564) and parsed==[54,56,462,473,473,6]
    assert chunks==[[a,min(a+64,473),2052+a,2052+min(a+64,473)]for a in range(0,473,64)]
    for lo,hi,k in fields:
        a,z=2052+lo,2052+hi
        assert 56<=lo<hi<=462
        assert k in ('xmlAttributeLeadSyntax','xmlAttributeQuote','xmlEmptyTagDelimiter','xmlOpenNameSyntax','xmlOpenTagDelimiter','xmlTagWhitespace')
        assert not any(a<v and u<z for u,v in spent[h,i]) and not any(a<v and u<z for u,v,*_ in delta[h,i])
        k='nestedCompound.'+k
        delta[h,i].append([a,z,k,2573,'plain']);proposal.append([h,i,a,z,k,'outside',[2052,2525]]);counts[k]+=z-a
assert len(O['rows'])==2 and len(proposal)==120 and sum(counts.values())==444
assert counts=={'nestedCompound.'+k:v for k,v in O['syntax'].items()}
for rr in delta.values():rr.sort()
left=dict(p['offsetNamespaces']);assert left['extracted']==6446163 and left['thirdPtySTGStoreOutside']==812
left['extracted']-=444;left['thirdPtySTGStoreOutside']-=444
ledger=dict(through=2573,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for(h,i),rr in sorted(delta.items())],
            **{k:p[k]for k in ('rankSHA256','definitionRankSHA256','cmgrRankSHA256','header2RankSHA256','cusPropsRankSHA256','thirdPtySTGStoreRankSHA256','cnfgObjsRankSHA256','visualStatesRankSHA256')},
            priorLedgerSHA256=previous,counts=dict(counts),
            priorOverlayMappedBytes=p['priorOverlayMappedBytes']|{'CusProps':80834},priorOverlaySpanCount=oldCount)
for k in ('EXP186/atlas.json.xz','EXP276/ranges.json.gz'):pins[k]=digest((S/k).read_bytes())
print(json.dumps(dict(ledger=ledger,proposal=sorted(proposal),pins=pins),sort_keys=True,separators=(',',':')))
