from collections import Counter, defaultdict
from math import isfinite
from pathlib import Path
import json
import lzma
import struct
import sys

S = Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f"EXP{n}")for n in (183,203,266,562,567,598)]
from arrays import inputs
from short_reference_prefixes import body_width, component
from standalone_topology_prefixes import PAIR, prefix

marks=defaultdict(list)
if sys.argv[3] != "-":
    for h,i,code,a,z in json.loads(lzma.decompress(Path(sys.argv[3]).read_bytes())):
        marks[h,i].append((a,z))
out=[]
groups=defaultdict(Counter)

def history_versions(data):
    # Read History framing from the bytes, not the optional map annotations.
    at = 0
    def take(n):
        nonlocal at
        if at+n>len(data):
            raise ValueError("truncated History")
        q=data[at:at+n]
        at+=n
        return q

    def integer(n):
        return int.from_bytes(take(n),"little")

    def klass():
        t=integer(2)
        if t==65535:
            take(2)
            take(integer(2))
        elif not t&32768:
            raise ValueError("missing History class")

    klass()
    n=integer(4)
    if n>1000:
        raise ValueError("too many History records")
    codes=set()
    for _ in range(n):
        take(10)
        n=integer(1)
        if n==255:
            if integer(2)!=65534:
                raise ValueError("bad counted History string")
            n=integer(1)*2
        take(n)
        codes.add(integer(4))
        klass()
        dates=integer(4)
        if dates>100:
            raise ValueError("too many build dates")
        take(4*dates)
    return codes
def account(f,s,v):
    code=f["version"]
    C=groups[v]
    for a,z in q:
        if z-v<a:continue
        data=b[z-v:z]
        c,=struct.unpack_from("<I",data)
        C["candidates"]+=1
        if c not in releases:continue
        C["releaseMatches"]+=1
        C["code"+str(code)]+=1
        C["codeEarlier"]+=c<code
        high=0x8000<=struct.unpack_from("<H",data,len(data)-2)[0]<65535
        C["outerTag"]+=high
        if not high:
            continue
        for sh in (-4,-2,2,4):
            if z-v+sh>=a:
                C["shiftedRelease"]+=struct.unpack_from("<I",b,z-v+sh)[0] in releases
        for j,x in enumerate(data[4:-2],4):
            if x:
                C[("nonzeroByte",j-v)]+=1
        if v==88:
            bits=b[z-10:z-2]
            distance,=struct.unpack("<d",bits)
            C["nontrivialValue"]+=isfinite(distance) and 0<distance<10
            C["zerosBefore10"]+=b[z-84:z-10]==bytes(74)
            C["zerosBefore18"]+=b[z-84:z-18]==bytes(66)
            C["zerosBefore14"]+=b[z-84:z-14]==bytes(70)
            C["sameCounter"]+=b[z-18:z-14]==b[z-14:z-10]
            C["marker14_01"]+=struct.unpack_from("<I",b,z-14)[0]in (0,1)
            if not (isfinite(distance) and 0<distance<10):continue
            if b[z-84:z-18]!=bytes(66):continue
        elif v==16:
            C["zerosInner"]+=data[4:-2]==bytes(10)
            if data[4:-2]!=bytes(10):continue
        out.append([f["sha"],s["id"],code,a,z,v,c])

for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    code=f["version"]
    ss={s["type"]:s for s in f["streams"]}
    try: releases={v for v in history_versions(ss["History"]["data"]) if v<=code}
    except (AssertionError,IndexError,KeyError,UnicodeError,ValueError,struct.error): releases=set()
    releases.add(code)
    w=body_width(code)
    for s in f["streams"]:
        if s["type"]!="Config-N-ResolvedFeatures":continue
        b=s["data"]
        if marks:
            q=marks.get((f["sha"][:8],s["id"]),())
        else:
            rr=[]
            for m in PAIR.finditer(b):
                p=m.start()-20
                if not prefix(b,p):continue
                a=component(b,p,w)
                if a is not None and a>90:rr.append((a-90,a-2))
            q=sorted(set(rr))
        for v in (16,88):
            account(f,s,v)
for v,c in groups.items():
    print(v,[(k,n)for k,n in c.items()if isinstance(k,str)])
    print(v,[(k[1],n)for k,n in c.items()if isinstance(k,tuple)])
Path(sys.argv[4]).write_text(json.dumps(dict(rows=sorted(out)),separators=(",",":"))+"\n")
