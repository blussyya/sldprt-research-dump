from collections import defaultdict,Counter
from hashlib import sha256
from pathlib import Path
import bisect,json,lzma,subprocess,sys

def digest(b):return sha256(b).hexdigest()
def ready(p):return json.loads(p.read_bytes())
S=Path(sys.argv[1]).resolve()
if sys.argv[2]=='--stdin':
    import base64
    d=json.load(sys.stdin)
    O=json.loads(lzma.decompress(base64.b64decode(d['original'],validate=True)))
    N={'counts':d['netCounts']}
    newestRaw=d['ledger2524'].encode()
    headRaw=d['ledger2525'].encode()
    longerRaw=d['ledger2526'].encode()
    pairRaw=d['ledger2527'].encode()
    wordsRaw=d['ledger2528'].encode()
    tailRaw=d['ledger2529'].encode()
    extendedRaw=d['ledger2530'].encode()
    propsRaw=d['ledger2531'].encode()
    rosterRaw=d['ledger2532'].encode()
    materialRaw=d['ledger2533'].encode()
    latestDefRaw=d['ledger2523'].encode()
    latestCmgrRaw=d['ledger2522'].encode()
    cmgrLedgerRaw=d['ledger2521'].encode()
    defLedgerRaw=d['ledger2520'].encode()
    lastRaw=d['ledger2519'].encode()
    topRaw=d['ledger2518'].encode()
    finalRaw=d['ledger2517'].encode()
    nextRaw=d['ledger2513'].encode()
    previousRaw=d['ledger2509'].encode()
    latestRaw=d['ledger2512'].encode()
else:
    D=Path(sys.argv[2])
    O=json.loads(lzma.decompress((D/'original.json.xz').read_bytes()))
    N=json.loads(lzma.decompress((D/'net.json.xz').read_bytes()))
    newestRaw=(S/'EXP2524/ledger.json').read_bytes()
    headRaw=(S/'EXP2525/ledger.json').read_bytes()
    longerRaw=(S/'EXP2526/ledger.json').read_bytes()
    pairRaw=(S/'EXP2527/ledger.json').read_bytes()
    wordsRaw=(S/'EXP2528/ledger.json').read_bytes()
    tailRaw=(S/'EXP2529/ledger.json').read_bytes()
    extendedRaw=(S/'EXP2530/ledger.json').read_bytes()
    propsRaw=(S/'EXP2531/ledger.json').read_bytes()
    rosterRaw=(S/'EXP2532/ledger.json').read_bytes()
    materialRaw=(S/'EXP2533/ledger.json').read_bytes()
    nextRaw=(S/'EXP2513/ledger.json').read_bytes()
    latestDefRaw=(S/'EXP2523/ledger.json').read_bytes()
    latestCmgrRaw=(S/'EXP2522/ledger.json').read_bytes()
    cmgrLedgerRaw=(S/'EXP2521/ledger.json').read_bytes()
    defLedgerRaw=(S/'EXP2520/ledger.json').read_bytes()
    lastRaw=(S/'EXP2519/ledger.json').read_bytes()
    topRaw=(S/'EXP2518/ledger.json').read_bytes()
    finalRaw=(S/'EXP2517/ledger.json').read_bytes()
    previousRaw=(S/'EXP2509/ledger.json').read_bytes()
    latestRaw=(S/'EXP2512/ledger.json').read_bytes()
oldExtra=json.loads(previousRaw);latest=json.loads(latestRaw)
assert oldExtra['through']==2509 and latest['through']==2512
base=ready(S/'EXP2181/delta-and-ledger.json')['offsetNamespaces']
currentPath=S/'EXP2431/ledger.json';current=ready(currentPath)
rankBytes=subprocess.check_output(['python3','-B',str(S/'EXP2181/rank.py'),str(S)],timeout=180)
rankSha=digest(rankBytes);assert current['through']==2431 and current['rankSHA256']==rankSha
R=json.loads(rankBytes)['rows'];R0=defaultdict(list);families={}
for h,i,c,a,z,l,r,n,k in R:
    R0[h,i].append((a,z,c,k,l,r,n))
    if k=='Config-N' and (l,r)==('draftingStandard.framedNameCString','draftingExclusionList.prefixWordsUnknown'):
        families[h,i,a,z]=(c,n)
assert len(families)==149 and sum(z-a for h,i,a,z in families)==38785
for key,v in R0.items():
    v.sort()
    assert all(x[1]<=y[0] for x,y in zip(v,v[1:]))
def contains(h,i,a,z):
    rr=R0[h,i]
    j=bisect.bisect_right(rr,(a,1<<62))-1
    assert 0<=j<len(rr)
    lo,hi,c,k,l,r,n=rr[j]
    assert lo<=a<z<=hi<=n,(h,i,a,z,rr[j])
    return k
spent=defaultdict(list);used=Counter();pins={}
def remember(h,i,a,z,source):
    k=contains(h,i,a,z)
    assert not any(a<q and p<z for p,q,_ in spent[h,i]),(h,i,a,z,source)
    spent[h,i].append((a,z,source));used[k]+=z-a
def pin(p):
    pins[str(p.relative_to(S))]=digest(p.read_bytes())
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262):
    p=S/f'EXP{n}'/'proposal.json';pin(p)
    for h,i,a,z,*_ in ready(p):remember(h,i,a,z,n)
ledgers=(2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371,2392,2395,2402,2408,2417,2431)
prior=None
for n in ledgers:
    p=S/f'EXP{n}'/'ledger.json';pin(p)
    j=ready(p);assert j['rankSHA256']==rankSha
    if prior is not None:assert j['priorLedgerSHA256']==prior
    prior=digest(p.read_bytes())
    for h,i,k,rr in j['extractedDelta']:
        assert k is None
        for a,z,*_ in rr:remember(h,i,a,z,n)
assert sum(used.values())==base['extracted']-current['offsetNamespaces']['extracted']==10031
assert used['Config-N-ResolvedFeatures']==base['resolvedFeatures']-current['offsetNamespaces']['resolvedFeatures']==6746
assert used['Config-N']==base['ordinaryConfig']-current['offsetNamespaces']['ordinaryConfig']==3285
pins['EXP2181/delta-and-ledger.json']=digest((S/'EXP2181/delta-and-ledger.json').read_bytes())
assert oldExtra['rankSHA256']==rankSha and oldExtra['priorLedgerSHA256']==digest(currentPath.read_bytes())
for h,i,j,rr in oldExtra['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2509)
assert sum(used.values())==10203 and len([w for v in spent.values() for w in v])==2216
pins['EXP2509/ledger.json']=digest(previousRaw)
assert latest['rankSHA256']==rankSha and latest['priorLedgerSHA256']==digest(previousRaw)
for h,i,j,rr in latest['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2512)
assert sum(used.values())==13717 and sum(len(v)for v in spent.values())==2550
pins['EXP2512/ledger.json']=digest(latestRaw)
new=json.loads(nextRaw)
assert new['through']==2513 and new['rankSHA256']==rankSha and new['priorLedgerSHA256']==digest(latestRaw)
for h,i,j,rr in new['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2513)
assert sum(used.values())==14053 and sum(len(v)for v in spent.values())==2606
pins['EXP2513/ledger.json']=digest(nextRaw)
final=json.loads(finalRaw)
assert final['through']==2517 and final['rankSHA256']==rankSha and final['priorLedgerSHA256']==digest(nextRaw)
for h,i,j,rr in final['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2517)
assert sum(used.values())==14311 and sum(len(v)for v in spent.values())==2610
pins['EXP2517/ledger.json']=digest(finalRaw)
top=json.loads(topRaw)
assert top['through']==2518 and top['rankSHA256']==rankSha and top['priorLedgerSHA256']==digest(finalRaw)
for h,i,j,rr in top['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2518)
assert sum(used.values())==22463 and sum(len(v)for v in spent.values())==3198
pins['EXP2518/ledger.json']=digest(topRaw)
last=json.loads(lastRaw)
assert last['through']==2519 and last['rankSHA256']==rankSha and last['priorLedgerSHA256']==digest(topRaw)
for h,i,j,rr in last['extractedDelta']:
    assert j is None
    for a,z,*_ in rr:remember(h,i,a,z,2519)
assert sum(used.values())==24815 and sum(len(v)for v in spent.values())==3492
pins['EXP2519/ledger.json']=digest(lastRaw)
# The RF/Config rank predates the four EXP2181 declarations; they are already in base.
baseDelta=ready(S/'EXP2181/delta-and-ledger.json')['delta']
assert sum(len(rr)for h,i,j,rr in baseDelta)==4
for h,i,j,rr in baseDelta:
    assert j is None
    for a,z,*_ in rr:
        assert contains(h,i,a,z)=='Config-N-ResolvedFeatures'
        assert not any(a<v and u<z for u,v,_ in spent[h,i])
if sys.argv[2]!='--stdin':
    defraw=subprocess.check_output(['python3','-B',str(S/'EXP2520/rank_definition.py'),str(S),'rank'],timeout=180).rstrip(b'\n')
else:
    defraw=subprocess.check_output(['python3','-B','-c',d['definitionRankScript'],str(S),'rank'],timeout=180).rstrip(b'\n')
ds=digest(defraw)
assert ds=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'
dr=json.loads(defraw)
assert sum(q[4]-q[3]for q in dr)==97031
definitions={}
for h,i,c,a,z,l,r,n,k in dr:
    assert k=='Definition' and (h,i) not in R0 and (h,i) not in spent
    if (l,r)==('definition.journalName','<end>'):
        definitions[h,i]=(c,a,z,n)
assert len(definitions)==209
defLedger=json.loads(defLedgerRaw)
assert defLedger['through']==2520 and defLedger['rankSHA256']==rankSha and defLedger['definitionRankSHA256']==ds
assert defLedger['priorLedgerSHA256']==digest(lastRaw)
defSpent={}
for h,i,j,rr in defLedger['extractedDelta']:
    assert j is None and (h,i) not in defSpent
    c,lo,hi,n=definitions[h,i]
    assert [(a,z)for a,z,*_ in rr]==[(lo+k,lo+k+4)for k in (47,53,59)]
    assert all(k=='definitionJournalTail.emptyCString' for a,z,k,*_ in rr)
    defSpent[h,i]=rr
assert len(defSpent)==205 and sum(z-a for rr in defSpent.values()for a,z,*_ in rr)==2460
pins['EXP2520/ledger.json']=digest(defLedgerRaw)
if sys.argv[2]!='--stdin':
    cmraw=subprocess.check_output(['python3','-B',str(S/'EXP2521/rank_cmgr.py'),str(S),'rank'],timeout=180).rstrip(b'\n')
else:
    cmraw=subprocess.check_output(['python3','-B','-c',d['cmgrRankScript'],str(S),'rank'],timeout=180).rstrip(b'\n')
cs=digest(cmraw)
assert cs=='767225d975dcb0b50333934335573fa9ef59df48539ce5caa83b1f78e576d0f0'
cr=json.loads(cmraw)
assert sum(q[4]-q[3]for q in cr)==506051
starts={}
for h,i,c,a,z,l,r,n,k in cr:
    assert k=='CMgr' and (h,i) not in R0 and (h,i) not in spent and (h,i) not in defSpent
    if (l,r)==('<start>','cmgrTail.earlierExactFiletimeCopy'):
        assert a==0
        starts[h,i]=(c,z,n)
assert len(starts)==178
cmgrLedger=json.loads(cmgrLedgerRaw)
assert cmgrLedger['through']==2521 and cmgrLedger['rankSHA256']==rankSha and cmgrLedger['definitionRankSHA256']==ds and cmgrLedger['cmgrRankSHA256']==cs
assert cmgrLedger['priorLedgerSHA256']==digest(defLedgerRaw)
oldCmgr=defaultdict(list);oldCount=Counter()
for h,i,j,rr in cmgrLedger['extractedDelta']:
    assert j is None
    c,z,n=starts[h,i]
    for a,q,k,*_ in rr:
        assert (a,q,k) in ((z-68,z-64,'cmgrStart.historyCorroboratedReleaseLE32'),(z-56,z-52,'cmgrStart.historyCorroboratedBuildDayLE32'))
        oldCmgr[h,i].append((a,q))
        oldCount[k]+=q-a
assert sum(len(rr)for rr in oldCmgr.values())==327 and sum(oldCount.values())==1308
pins['EXP2521/ledger.json']=digest(cmgrLedgerRaw)
latestCmgr=json.loads(latestCmgrRaw)
assert latestCmgr['through']==2522 and latestCmgr['rankSHA256']==rankSha and latestCmgr['definitionRankSHA256']==ds and latestCmgr['cmgrRankSHA256']==cs
assert latestCmgr['priorLedgerSHA256']==digest(cmgrLedgerRaw)
more=Counter()
for h,i,j,rr in latestCmgr['extractedDelta']:
    assert j is None
    c,z,n=starts[h,i]
    expected=[(z-50,z-46,'cmgrStart.emptyCString')]
    if z==147:expected.append((44,48,'cmgrStart.emptyCString'))
    elif z==199:expected.extend([(44,80,'cmgrStart.headerLogNameCopyCString'),(96,100,'cmgrStart.emptyCString')])
    assert sorted((a,q,k)for a,q,k,*_ in rr)==sorted(expected)
    for a,q,k,*_ in rr:
        assert not any(a<v and u<q for u,v in oldCmgr[h,i])
        oldCmgr[h,i].append((a,q))
        more[k]+=q-a
assert sum(more.values())==1396 and sum(len(v)for v in oldCmgr.values())==652
pins['EXP2522/ledger.json']=digest(latestCmgrRaw)
defRanges=defaultdict(list);rootGaps={}
for h,i,c,a,z,l,r,n,k in dr:
    assert k=='Definition'
    defRanges[h,i].append((a,z,l,r))
    if (l,r)==('definition.transformScale','definitionDrafting.standardClassDeclaration'):
        rootGaps[h,i]=(c,a,z,n)
assert len(rootGaps)==213
assert sum(z-a for c,a,z,n in rootGaps.values())==10216
for r in defRanges.values():
    r.sort()
    assert all(q[1]<=v[0]for q,v in zip(r,r[1:]))
latestDef=json.loads(latestDefRaw)
assert latestDef['through']==2523 and latestDef['rankSHA256']==rankSha and latestDef['definitionRankSHA256']==ds and latestDef['cmgrRankSHA256']==cs
assert latestDef['priorLedgerSHA256']==digest(latestCmgrRaw)
recent=defaultdict(list);recentCounts=Counter()
for h,i,j,rr in latestDef['extractedDelta']:
    assert j is None
    for a,z,k,*_ in rr:
        assert any(u<=a<z<=v for u,v,*_ in defRanges[h,i]) and z-a==32
        assert not any(a<v and u<z for u,v,*_ in defSpent.get((h,i),[]))
        if k=='definitionRoot.environmentSecondTupleCopyLE64UnknownRole':
            c,lo,hi,n=rootGaps[h,i]
            assert (a,z)==(lo+2,lo+34)
        else:
            assert k=='definitionEnvironment.secondTupleCopyLE64UnknownRole'
            assert h.startswith('05187d94')and(i,a,z)==(7,2375,2407)
        recent[h,i].append((a,z,k))
        recentCounts[k]+=z-a
assert recentCounts=={'definitionRoot.environmentSecondTupleCopyLE64UnknownRole':6304,'definitionEnvironment.secondTupleCopyLE64UnknownRole':32}
assert sum(len(rr)for rr in recent.values())==198
pins['EXP2523/ledger.json']=digest(latestDefRaw)

newest=json.loads(newestRaw)
assert newest['through']==2524 and newest['rankSHA256']==rankSha and newest['definitionRankSHA256']==ds and newest['cmgrRankSHA256']==cs
assert newest['priorLedgerSHA256']==digest(latestDefRaw)
newestSpans=defaultdict(list);newestCounts=Counter()
for h,i,j,rr in newest['extractedDelta']:
    assert j is None
    for a,z,k,*_ in rr:
        assert any(u<=a<z<=v for u,v,*_ in defRanges[h,i])
        assert not any(a<v and u<z for u,v,*_ in defSpent.get((h,i),[]))
        assert not any(a<v and u<z for u,v,*_ in recent[h,i])
        assert not any(a<v and u<z for u,v,*_ in newestSpans[h,i])
        newestSpans[h,i].append((a,z,k));newestCounts[k]+=z-a
assert sum(newestCounts.values())==1386 and sum(len(rr)for rr in newestSpans.values())==396
assert newestCounts==newest['counts']
pins['EXP2524/ledger.json']=digest(newestRaw)
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='Header2':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert sum(q[4]-q[3]for q in raw)==63974\nassert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'\nsel=[q for q in raw if q[5:7]==['headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32']]\nassert len(sel)==155 and sum(q[4]-q[3]for q in sel)==11790\nif mode=='rank':\n print(json.dumps(raw,separators=(',',':')))\nelif mode=='scope':\n print(json.dumps(dict(rows=sel),separators=(',',':')))\nelse:raise ValueError(mode)\n"
hr=subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'rank'],timeout=180).rstrip(b'\n')
hs=digest(hr);assert hs=='2d6ae2d925c4db6b0e8106f32bc1e1b9789f2f8f403dc950fec5e9e3eaa1bcca'
hdr=json.loads(hr)
assert sum(q[4]-q[3]for q in hdr)==63974
fences={}
for h,i,c,a,z,l,r,n,k in hdr:
    assert k=='Header2' and all((h,i) not in v for v in (R0,spent,defRanges,oldCmgr))
    if (l,r)==('headerLog.fileDefinitionString','headerStamp.prePairModelStampsWord0CopyLE32'):
        assert (h,i) not in fences;fences[h,i]=(c,a,z,n)
assert len(fences)==155 and sum(z-a for c,a,z,n in fences.values())==11790

head=json.loads(headRaw)
assert head['through']==2525 and head['rankSHA256']==rankSha and head['definitionRankSHA256']==ds and head['cmgrRankSHA256']==cs and head['header2RankSHA256']==hs
assert head['priorLedgerSHA256']==digest(newestRaw)
headerSpent={}
for h,i,j,rr in head['extractedDelta']:
    assert j is None and (h,i) not in headerSpent and len(rr)==1
    c,a,z,n=fences[h,i]
    assert rr[0][:3]==[a+2,z-3,'headerLog.secondCountedUnicodeCStringUnknownRole']
    headerSpent[h,i]=rr
assert len(headerSpent)==126 and sum(z-a for rr in headerSpent.values()for a,z,*_ in rr)==3540
pins['EXP2525/ledger.json']=digest(headRaw)

longer=json.loads(longerRaw)
assert longer['through']==2526 and longer['rankSHA256']==rankSha and longer['definitionRankSHA256']==ds and longer['cmgrRankSHA256']==cs and longer['header2RankSHA256']==hs
assert longer['priorLedgerSHA256']==digest(headRaw)
longerSpent={}
for h,i,j,rr in longer['extractedDelta']:
    assert j is None and (h,i) not in longerSpent and (h,i) not in headerSpent
    c,a,z,n=fences[h,i]
    assert all(a<=x<y<=z for x,y,*_ in rr)and all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    longerSpent[h,i]=rr
assert len(longerSpent)==22 and sum(len(rr)for rr in longerSpent.values())==109 and sum(z-a for rr in longerSpent.values()for a,z,*_ in rr)==1504
pins['EXP2526/ledger.json']=digest(longerRaw)
pairFences={}
for h,i,c,a,z,l,r,n,k in hdr:
    if (l,r)==('headerStamp.prePairModelStampsWord0CopyLE32','headerStamp.modelStampsWord8CopyLE32'):
        pairFences[h,i]=(c,a,z,n)
assert len(pairFences)==195 and sum(z-a for c,a,z,n in pairFences.values())==10318

pair=json.loads(pairRaw)
assert pair['through']==2527 and pair['rankSHA256']==rankSha and pair['definitionRankSHA256']==ds and pair['cmgrRankSHA256']==cs and pair['header2RankSHA256']==hs
assert pair['priorLedgerSHA256']==digest(longerRaw)
pairSpent={}
for h,i,j,rr in pair['extractedDelta']:
    assert j is None and (h,i) not in pairSpent
    c,a,z,n=pairFences[h,i]
    assert all(a<=x<y<=z for x,y,*_ in rr)and all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    assert all(not any(x<v and u<y for u,v,*_ in headerSpent.get((h,i),[])) for x,y,*_ in rr)
    assert all(not any(x<v and u<y for u,v,*_ in longerSpent.get((h,i),[])) for x,y,*_ in rr)
    pairSpent[h,i]=rr
assert len(pairSpent)==195 and sum(len(rr)for rr in pairSpent.values())==640 and sum(z-a for rr in pairSpent.values()for a,z,*_ in rr)==4370
pins['EXP2527/ledger.json']=digest(pairRaw)

words=json.loads(wordsRaw)
assert words['through']==2528 and words['rankSHA256']==rankSha and words['definitionRankSHA256']==ds and words['cmgrRankSHA256']==cs and words['header2RankSHA256']==hs
assert words['priorLedgerSHA256']==digest(pairRaw)
wordSpent={}
for h,i,j,rr in words['extractedDelta']:
    assert j is None and (h,i) not in wordSpent
    c,a,z,n=pairFences[h,i]
    assert all(a<=x<y<=z and y-x==4 for x,y,*_ in rr)and all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    for x,y,*_ in rr:
        for layer in (headerSpent,longerSpent,pairSpent):
            assert not any(x<v and u<y for u,v,*_ in layer.get((h,i),[]))
    wordSpent[h,i]=rr
assert sum(len(rr)for rr in wordSpent.values())==253 and sum(z-a for rr in wordSpent.values()for a,z,*_ in rr)==1012
pins['EXP2528/ledger.json']=digest(wordsRaw)
tailFences={}
for h,i,c,a,z,l,r,n,k in hdr:
    if (l,r)==('headerStamp.modelStampsWord0CopyLE32','<end>'):
        tailFences[h,i]=(c,a,z,n)
assert len(tailFences)==195 and sum(z-a for c,a,z,n in tailFences.values())==28952

tail=json.loads(tailRaw)
assert tail['through']==2529 and tail['rankSHA256']==rankSha and tail['definitionRankSHA256']==ds and tail['cmgrRankSHA256']==cs and tail['header2RankSHA256']==hs
assert tail['priorLedgerSHA256']==digest(wordsRaw)
tailSpent={}
for h,i,j,rr in tail['extractedDelta']:
    assert j is None and (h,i) not in tailSpent and len(rr)==1
    c,a,z,n=tailFences[h,i];assert rr[0][:3]==[a+22,a+26,'headerTail.corroboratedUnixSecondsLE32']
    assert all(not(a+22<v and u<a+26)for layer in(headerSpent,longerSpent,pairSpent,wordSpent)for u,v,*_ in layer.get((h,i),[]))
    tailSpent[h,i]=rr
assert len(tailSpent)==122 and sum(z-a for rr in tailSpent.values()for a,z,*_ in rr)==488
pins['EXP2529/ledger.json']=digest(tailRaw)
longFences={}
for h,i,c,a,z,l,r,n,k in hdr:
    if (l,r)==('headerLog.fileDefinitionString','<end>'):
        longFences[h,i]=(c,a,z,n)
assert len(longFences)==14 and sum(z-a for c,a,z,n in longFences.values())==9414

extended=json.loads(extendedRaw)
assert extended['through']==2530 and extended['rankSHA256']==rankSha and extended['definitionRankSHA256']==ds and extended['cmgrRankSHA256']==cs and extended['header2RankSHA256']==hs
assert extended['priorLedgerSHA256']==digest(tailRaw)
extendedSpent={}
for h,i,j,rr in extended['extractedDelta']:
    assert j is None and (h,i) not in extendedSpent
    c,a,z,n=longFences[h,i]
    assert all(a<=x<y<=z for x,y,*_ in rr)and all(x[1]<=y[0]for x,y in zip(rr,rr[1:]))
    for x,y,*_ in rr:
        for layer in (headerSpent,longerSpent,pairSpent,wordSpent,tailSpent):
            assert not any(x<v and u<y for u,v,*_ in layer.get((h,i),[]))
    extendedSpent[h,i]=rr
assert len(extendedSpent)==10 and sum(len(rr)for rr in extendedSpent.values())==119 and sum(z-a for rr in extendedSpent.values()for a,z,*_ in rr)==1506
pins['EXP2530/ledger.json']=digest(extendedRaw)
propertyFences={}
for h,i,c,a,z,l,r,n,k in cr:
    if r=='managerPropertyList.class':
        assert (h,i,a)not in propertyFences
        propertyFences[h,i,a]=(c,z,n,l)
assert len(propertyFences)==59 and sum(z-a for (h,i,a),(c,z,n,l)in propertyFences.items())==15274

props=json.loads(propsRaw)
assert props['through']==2531 and props['rankSHA256']==rankSha and props['definitionRankSHA256']==ds and props['cmgrRankSHA256']==cs and props['header2RankSHA256']==hs
assert props['priorLedgerSHA256']==digest(extendedRaw)
propsSpent=defaultdict(list)
for h,i,j,rr in props['extractedDelta']:
    assert j is None
    for x,y,l,*_ in rr:
        assert any(u<=x<y==v for (hh,ii,u),(c,v,n,old) in propertyFences.items()if (hh,ii)==(h,i))
        assert not any(x<v and u<y for u,v in oldCmgr.get((h,i),[]))
        assert not any(x<v and u<y for u,v,*_ in propsSpent[h,i])
        propsSpent[h,i].append((x,y,l))
assert sum(len(rr)for rr in propsSpent.values())==59 and sum(y-x for rr in propsSpent.values()for x,y,*_ in rr)==4118
pins['EXP2531/ledger.json']=digest(propsRaw)
allCmgr={}
for h,i,c,a,z,l,r,n,k in cr:
    assert (h,i,a) not in allCmgr
    allCmgr[h,i,a]=(c,z,n,l,r)
assert sum(z-a for(h,i,a),(c,z,n,l,r)in allCmgr.items())==506051

roster=json.loads(rosterRaw)
assert roster['through']==2532 and roster['rankSHA256']==rankSha and roster['definitionRankSHA256']==ds and roster['cmgrRankSHA256']==cs and roster['header2RankSHA256']==hs
assert roster['priorLedgerSHA256']==digest(propsRaw)
rosterSpent=defaultdict(list)
for h,i,j,rr in roster['extractedDelta']:
    assert j is None
    for x,y,l,*_ in rr:
        assert any(u<=x<y<=v for (hh,ii,u),(c,v,n,ll,r)in allCmgr.items()if (hh,ii)==(h,i))
        assert not any(x<v and u<y for u,v in oldCmgr.get((h,i),[]))
        assert not any(x<v and u<y for u,v,*_ in propsSpent.get((h,i),[]))
        assert not any(x<v and u<y for u,v,*_ in rosterSpent[h,i])
        rosterSpent[h,i].append((x,y,l))
assert sum(len(rr)for rr in rosterSpent.values())==163 and sum(y-x for rr in rosterSpent.values()for x,y,*_ in rr)==652
pins['EXP2532/ledger.json']=digest(rosterRaw)

material=json.loads(materialRaw)
assert material['through']==2533 and material['rankSHA256']==rankSha and material['definitionRankSHA256']==ds and material['cmgrRankSHA256']==cs and material['header2RankSHA256']==hs
assert material['priorLedgerSHA256']==digest(rosterRaw)
materialSpent=defaultdict(list)
for h,i,j,rr in material['extractedDelta']:
    assert j is None
    for x,y,l,*_ in rr:
        assert any(u<=x<y<=v for u,v,*_ in defRanges[h,i])
        for layer in(defSpent,recent,newestSpans,materialSpent):
            assert not any(x<v and u<y for u,v,*_ in layer.get((h,i),[]))
        materialSpent[h,i].append((x,y,l))
assert sum(len(rr)for rr in materialSpent.values())==33 and sum(y-x for rr in materialSpent.values()for x,y,*_ in rr)==834
pins['EXP2533/ledger.json']=digest(materialRaw)
rankcmd="from pathlib import Path\nimport sys,json,hashlib\nS=Path(sys.argv[1]).resolve()\nmode=sys.argv[2]\np=S/'EXP2112/rank.py'\nsource=p.read_text()\nassert source.count(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\")==1\nsource=source.replace(\"if name in ('Config-N-ResolvedFeatures','Config-N'):\",\"if name=='CusProps':\")\nassert source.count(\"2093)\\ndef new_delta\")==1\nsource=source.replace(\"2093)\\ndef new_delta\",\"2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\\ndef new_delta\")\ncontext={'__name__':'__main__'}\nexec(compile(source[:source.index(\"totals=Counter(\")],str(p),'exec'),context)\nraw=context['raw']\nassert len(raw)==163 and sum(x[4]-x[3]for x in raw)==102540 and all(x[3]==0 and x[4]==x[7] for x in raw)\nprint(json.dumps(dict(rows=raw),separators=(',',':')))\n"
cu=json.loads(subprocess.check_output([sys.executable,'-B','-c',rankcmd,str(S),'scope'],timeout=180))['rows']
cus=digest(json.dumps(cu,separators=(',',':')).encode())
assert cus=='97288a9ff3953b893ba02aca78107e68a4b43d184c8c85cfe9b71efaf3b68ba5'
assert O['rankSHA256']==cus
cusProps={}
for h,i,c,a,z,l,r,n,k in cu:
    assert k=='CusProps' and a==0 and z==n and (l,r)==('<start>','<end>')
    for layer in(R0,spent,defRanges,oldCmgr,allCmgr,headerSpent,longerSpent,pairSpent,wordSpent,tailSpent,extendedSpent,propsSpent,rosterSpent,materialSpent):
        assert (h,i) not in layer
    cusProps[h,i]=(c,n)
assert len(cusProps)==163 and sum(n for c,n in cusProps.values())==102540
assert O['counts']['streams']==163 and not O['refused'] and O['counts']['guardedNameOccurrences']==727
assert N['counts']['streams']==351 and N['counts']['guardedNameOccurrences']==1892 and N['counts']['nameGuardRefused']==52
assert O['shifted']['literalDeclaration']==O['shifted']['nameCString']==0
if 'shifted' in N:assert N['shifted']['literalDeclaration']==N['shifted']['nameCString']==0
counts=Counter();delta={};rows=[]
for h,i,c,n,rawHash,fields,nameRows in O['rows']:
    assert (h,i) in cusProps and cusProps[h,i]==(c,n)
    assert (h,i) not in delta and len(rawHash)==64
    assert all(0<=x<y<=n for x,y,k in fields)
    assert all(x[1]<=y[0]for x,y in zip(fields,fields[1:]))
    assert sorted([a,z]for a,z,k in fields if k=='cusProps.exactUserDefinedPropertyNameCString')==nameRows
    delta[h,i]=[]
    for x,y,label in fields:
        assert label.startswith('cusProps.')
        delta[h,i].append([x,y,label,2534,'plain'])
        rows.append([h,i,x,y,label,'outside',[0,n]])
        counts[label]+=y-x
assert len(delta)==163 and len(rows)==1823 and sum(counts.values())==33328
assert dict(counts)==O['mapped']
old=material['offsetNamespaces'];left=dict(old)
assert(old['extracted'],old['resolvedFeatures'],old['ordinaryConfig'],old['definitionOutside'],old['cmgrOutside'],old['header2Outside'])==(6568972,3683114,769694,86015,498577,51554)
left['extracted']-=33328;left['cusPropsOutside']=102540-33328
ledger=dict(through=2534,offsetNamespaces=left,extractedDelta=[[h,i,None,rr]for (h,i),rr in sorted(delta.items())],
            rankSHA256=rankSha,definitionRankSHA256=ds,cmgrRankSHA256=cs,header2RankSHA256=hs,cusPropsRankSHA256=cus,
            priorLedgerSHA256=digest(materialRaw),counts=dict(counts),
            priorOverlayMappedBytes=dict(used)|{'Definition':11016,'CMgr':7474,'Header2':12420},
            priorOverlaySpanCount=6977)
print(json.dumps(dict(proposal=sorted(rows),ledger=ledger,pins=pins),sort_keys=True,separators=(',',':')))
