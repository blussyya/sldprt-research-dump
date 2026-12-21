from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from struct import error
import json
import sys
S = Path(sys.argv[1])
sys.path.insert(0,str(S/"EXP221"))
from config_headers import declare, embedded, read

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()

failures=(AssertionError,IndexError,UnicodeError,ValueError,KeyError,error)
marker=declare("moHeader_c")
out=[]
stats=defaultdict(Counter)
cohort=defaultdict(Counter)
for l in sys.stdin:
    r=json.loads(l)
    g,c,s,rr=r["group"],r["code"],r["sel"],r["records"]
    d=stats[g];d["files"]+=1
    near={}; selectors={}
    independent=None; valid=None; documentBytes=None; documentTags=None
    if "document" in rr:
        b=b64decode(rr["document"][0]);assert sha256(b).hexdigest()==rr["document"][1]
        try:
            _pos, end, q, spans = read(b,c)
            q=[(x,n,tuple(tuple(v[1:]) for v in stamps)) for x,n,stamps in q]
            if q:
                independent=(end,rr["document"][1],len(q),sum(len(z[2]) for z in q));valid=q
                documentBytes=b[:end]
                documentTags=[a for a,z,label in spans if label=="classReference" and z<=end]
        except failures:pass
    if independent is not None:d["nonempty typed document logs"]+=1
    for k,(text,digest) in rr.items():
        if k=="document":continue
        raw=b64decode(text);assert sha256(raw).hexdigest()==digest
        tag=raw.find(marker)
        if tag<0:near[int(k)]=["no literal header"];continue
        if raw.count(marker)!=1:near[int(k)]=["several literal headers"];continue
        try:
            z,_,v,spans,kind=embedded(raw,tag,shift=2)
            for wrong in (0,1,3,4):
                try:
                    embedded(raw,tag,shift=wrong)
                except failures:pass
                else:raise RuntimeError("competing shift")
        except failures:near[int(k)]=["embedded typed log parse refused",tag];continue
        near[int(k)]=["typed embedded logs",tag,z,len(v),sum(len(x[2])for x in v),digest]
        if valid is not None and valid==v:
            selectors[int(k)]=near[int(k)]
            rel=[a-tag for a,b,label in spans if label=="classReference"]
            if documentTags==rel and len(documentBytes)==z-tag:
                compare=bytearray(raw[tag:z])
                n=sum(a!=b for a,b in zip(documentBytes,compare,strict=True))
                for a in rel:
                    compare[a:a+2]=(int.from_bytes(compare[a:a+2],"little")-2).to_bytes(2,"little")
                if compare==documentBytes:
                    near[int(k)].extend(["exact prefix after class shift",n,len(rel)])
                    d["embedded prefixes exact after local class shift"]+=1
    if not rr or not near: continue
    if selectors:d["at least one exact embedded log copy"]+=1
    if len(selectors)==1:d["only one exact embedded log copy"]+=1
    if len(selectors)>1:d["several exact embedded log copies"]+=1
    N=s["selected"]
    if N is not None and len(s["active"])==1 and s["active"]==[N] and s["managerRosterAgrees"]:
        d["named flagged selected source"]+=1
        if len(selectors)==1:
            d["unique copy agrees with known active number" if N in selectors else "unique copy disagrees with known active number"]+=1
            cohort[g,c]["agree" if N in selectors else "disagree"]+=1
            if N in selectors and r["modelHeaders"]==0:d["active copy with no separate model headers"]+=1
            if N in selectors and rr.keys()-{"document",str(N)}:d["active copy with sibling config streams"]+=1
    if independent and (selectors or any(a[0]=="typed embedded logs" for a in near.values())):
        out.append(dict(h=r["h"],group=g,code=c,config=N,flag=s["active"],
                        stamps=s["stamps"],modelHeaders=r["modelHeaders"],document=independent,
                        scopes=near,exact=sorted(selectors)))
out.sort(key=lambda v:v["h"])
case=next(q for q in out if q["h"].startswith("0fae4a96"))
assert case["flag"]==case["exact"]==[3] and case["stamps"]==[1,2,3] and case["modelHeaders"]==0
assert case["document"][0]==2804 and case["scopes"][3][:5]==["typed embedded logs",18,2822,40,45]
assert case["scopes"][3][-3:]==["exact prefix after class shift",84,84]
print(canonical(dict(summary=stats,byCode=[[g,c,n] for (g,c),n in sorted(cohort.items())],
                     namedHoldout=case,sourceRows=out)).decode())
