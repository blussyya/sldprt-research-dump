from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import struct
import sys

S=Path(__file__).resolve().parent.parent
if not (S/"EXP183").exists():
    S=Path("research/knowledge/evidence/scripts").resolve()
sys.path[:0]=[str(S/f"EXP{n}")for n in (183,266,527,567)]
from arrays import inputs
from component_body_fields import decl
from short_reference_prefixes import body_width,short,u16
from standalone_topology_prefixes import PAIR,prefix

BODY_NAMES=("moCompEdge_c","moCompFace_c","moCompVertex_c","moCompSolidBody_c","moCompSurfaceBody_c")
WIDTHS=(43,47,67,70,71,75,79,83,87)

def find_body(b,q,w,sep,lower):
    a=q-w-2-sep
    if a<max(4,lower) or not short(u16(b,a-2)) or u16(b,a)!=2:
        return None
    if sep and b[q-3]!=0:
        return None
    if w>=67 and b[a+43:a+59]!=b"\xff"*16:
        return None
    fields=struct.unpack_from("<6I",b,a+19)
    if any(fields[k] for k in (0,2,4,5)) or any(fields[k]>1 for k in (1,3)):
        return None
    if b[a+6]!=0:
        return None
    if w>=67 and b[a+59:a+min(w,79)]!=bytes(min(w,79)-59):
        return None
    return a


def main(root,maps,scope,dest):
    G=defaultdict(list)
    if scope.name!="-":
        for h,c,i,a,z in json.loads(lzma.decompress(scope.read_bytes())):
            G[h,i].append((a,z))
    C=Counter()
    rows=[]
    for f in inputs(root,maps):
        c=f["version"]
        w=body_width(c)
        for s in f["streams"]:
            if s["type"]!="Config-N":
                continue
            b=s["data"]
            if G:
                R=G.get((f["sha"],s["id"]),())
            else:
                R=sorted({(q-120,q) for m in PAIR.finditer(b) if (q:=m.start()-20)>=120 and prefix(b,q)})
            for lo,q in R:
                C["anchors"]+=1
                if not prefix(b,q):
                    C["noFollowingReference"]+=1
                    continue
                choices=[(v,sep,a)for v in WIDTHS for sep in (0,1)
                         if (a:=find_body(b,q,v,sep,lo))is not None]
                exact=[(v,sep,a)for v,sep,a in choices if v==w]
                if len(exact)!=1:
                    C["noWriterWidthMatch"]+=not exact
                    C["ambiguous"]+=len(exact)>1
                    continue
                writer_width,sep,a=exact[0]
                decls=[(n,a-2-len(decl(n)))for n in BODY_NAMES
                       if a-2-len(decl(n))>=lo and b.endswith(decl(n),0,a-2)]
                if len(decls)==1:
                    typename,begin=decls[0]
                    outer="literal"
                elif a-4>=lo and short(u16(b,a-4)):
                    typename,begin=None,a-4
                    outer="short"
                else:
                    typename,begin=None,a-2
                    outer="missing"
                C["checked"]+=1
                C["optionalZeroByte"]+=sep
                C["noSeparator"]+=not sep
                C["otherWidthCandidates"]+=len(choices)-1
                C["outer:"+outer]+=1
                value=lambda q:struct.unpack_from("<I",b,a+q)[0]
                release=value(79) if w==83 else None
                C["currentRelease"]+=release==c
                C["otherRelease"]+=release is not None and release!=c
                C["positiveBodyWord"]+=value(15)>0
                row=dict(h=f["sha"],stream=s["id"],code=c,lo=lo,at=a,width=w,end=a+w,
                         reference=q,separator=sep,outer=outer,start=begin,typename=typename,
                         bodyWord=value(15),flag23=value(23),flag31=value(31),release=release)
                rows.append(row)
    dest.write_text(json.dumps(dict(counts=C,rows=sorted(rows,key=lambda r:(r["h"],r["stream"],r["at"]))),
                               sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(C,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
