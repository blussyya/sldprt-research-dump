from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1]);d=Path(__file__).resolve().parent
def read(p):
    data=p.read_bytes()
    return lzma.decompress(data) if p.suffix==".xz"else data
scope={(h,i,c,a,z)for h,i,c,a,z,*_ in json.loads(read(d/"scope.json.xz"))["rows"]}
a=json.loads(read(d/"original.json.xz"));b=json.loads(read(d/"net.json.xz"))
assert a["counts"]["counted"]==806 and len(a["refused"])==5
assert b["counts"]["counted"]==177 and b["counts"]["long"]==0
for cohort in (a,b):
    assert all(cohort["counts"][n]==0 for n in ("shiftedPrefixMatch","shiftedGuidMatch","targetFirstRefShiftMatch","wrongCountSameEnd"))
priors=defaultdict(list)
for n,sha in {
 1908:"e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f",
 1921:"3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567",
 1934:"bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4",
 1941:"bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d",
 1946:"79d45589c08d460342efe65db809efd473229487397626b667d278a0fbcf0b6e",
 1990:"1f2143324abb5d6aef09d00be8bb7bc0679fbde71902d5df19ceb16261adf918",
 1991:"f9de29e164bd7d966711b37c803cbf8acdefc537c5697ef5a23aa8ba828eff9e",
}.items():
    p=s/f"EXP{n}"/("delta.json.xz" if n==1908 else "delta.json")
    raw=read(p);assert sha256(raw).hexdigest()==sha
    for h,i,j,r in json.loads(raw):
        assert j is None
        priors[h,i].extend((x,y)for x,y,*_ in r)
delta=defaultdict(list);C=Counter()
for h,i,c,start,z,n,end,footer,short,long,*_ in a["rows"]:
    assert (h,i,c,start,z)in scope
    assert start<end<z and end-start==2*short+6*long and n==short+long+1
    k=h[:8],i
    assert all(y<=start or end<=x for x,y in priors[k])
    label=("shortAndExtendedReferences" if short and long else "extendedReferences" if long else "shortReferences")
    C[label]+=end-start
    delta[k].append([start,end,"guidPrecedingArchiveList."+label,1998,"outside"])
assert sum(C.values())==18564 and len(delta)==6
out=[[h,i,None,sorted(r)]for (h,i),r in sorted(delta.items())]
assert all(x[1]<=y[0]for _,_,_,r in out for x,y in zip(r,r[1:]))
f=Path(sys.argv[2]);f.write_text(json.dumps(out,separators=(",",":"))+"\n")
base=s/"EXP1994"/"counts.json";prior=json.loads(base.read_bytes())
physical=prior["remainingBytes"]["extracted"]-sum(C.values())
rf=prior["remainingResolvedFeatures"]-sum(C.values())
assert (physical,rf)==(6672193,3704886)
print(json.dumps(dict(priorCountsSHA256=sha256(base.read_bytes()).hexdigest(),deltaSHA256=sha256(f.read_bytes()).hexdigest(),
   additions=C,newExtractedBytes=sum(C.values()),remainingResolvedFeatures=rf,
   remainingBytes=dict(extracted=physical,expanded=prior["remainingBytes"]["expanded"]),
   extractedExplicitUnknown=prior["extractedExplicitUnknown"],expandedExplicitUnknown=prior["expandedExplicitUnknown"]),
   sort_keys=True,separators=(",",":")))
