from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1]);d=Path(__file__).resolve().parent
def read(p):return lzma.decompress(p.read_bytes())if p.suffix==".xz"else p.read_bytes()
index={(h,i,c,a,z)for h,i,c,a,z,*_ in json.loads(read(d/"scope.json.xz"))["rows"]}
archive=json.loads(read(d/"original.json.xz"))
native=json.loads(read(d/"native-original.json.xz"))
B={(r["h"],r["i"],r["a"]):r for r in native}
assert len(B)==len(archive["rows"])==31
for n,path,H in [
 (1908,"delta.json.xz","e1c5cde92a66d6b3d0e905feddf9c131512095163518caee9c0189cfdb4d2e9f"),
 (1921,"delta.json","3c06b7aeda069c9380d593ffd7fb384c1fcb8be2ff24663cd51e75032a70e567"),
 (1934,"delta.json","bbfc72da695a1f0703d7049ede4bdd80b95fc97f2233df356e59b2d0e24c07b4"),
 (1941,"delta.json","bd163e6f4c59f2367c25fdfa5a89ff7cfb564b0b30ca935db8bef6b8b9f1864d"),
 (1946,"delta.json","79d45589c08d460342efe65db809efd473229487397626b667d278a0fbcf0b6e"),
 (1990,"delta.json","1f2143324abb5d6aef09d00be8bb7bc0679fbde71902d5df19ceb16261adf918"),
 (1991,"delta.json","f9de29e164bd7d966711b37c803cbf8acdefc537c5697ef5a23aa8ba828eff9e"),
 (1996,"delta.json","3c0cfc48e3e83bd6b06ccfebd1ce287c732dc32535969bf5d5b5af792fdc34da"),
 (1998,"delta.json.xz",None),
]:
    p=s/f"EXP{n}"/path;data=read(p)
    if H is None:
        expected=json.loads((p.parent/"counts.json").read_bytes())["deltaSHA256"]
    else:expected=H
    assert sha256(data).hexdigest()==expected
    ranges={(h,i):r for h,i,j,r in json.loads(data) if j is None}
    for h,i,c,a,z in index:
        assert all(y<=a or z<=x for x,y,*_ in ranges.get((h[:8],i),[]))
D=defaultdict(list)
for h,i,c,a,z,t,w,source,n,earlier,shifts,foreign,all_foreign,raw,prefix in archive["rows"]:
    assert (h,i,c,a,z)in index and (t,w)==(74,1) and not shifts and not foreign
    r=B.pop((h,i,a));assert (r["code"],r["z"],r["source"],r["rawHash"],r["prefixHash"])==(c,z,source,raw,prefix)
    assert r["ownFacts"] and not any(r["shiftHits"]) and not r["wrongOwnerOccurrences"]
    D[h[:8],i].append([a,a+4,"copiedNamingLink.checkedSameScopeType74WordLE32",2004,"outside"])
assert not B
out=[[h,i,None,sorted(r)]for (h,i),r in sorted(D.items())]
assert len(out)==9 and sum(y-x for _,_,_,r in out for x,y,*_ in r)==124
f=Path(sys.argv[2]);f.write_text(json.dumps(out,separators=(",",":"))+"\n")
base=s/"EXP2000"/"counts.json";prev=json.loads(base.read_bytes());key="remainingResolvedFeatures"
print(json.dumps(dict(priorCountsSHA256=sha256(base.read_bytes()).hexdigest(),deltaSHA256=sha256(f.read_bytes()).hexdigest(),
                      newExtractedBytes=124,remainingBytes={"extracted":prev["remainingBytes"]["extracted"]-124,
                      "expanded":prev["remainingBytes"]["expanded"]},remainingResolvedFeatures=prev[key]-124),
                 sort_keys=True,separators=(",",":")))
