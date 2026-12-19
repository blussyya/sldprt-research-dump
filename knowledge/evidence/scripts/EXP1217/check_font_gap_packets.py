from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import re
import struct
import sys

S=Path(__file__).resolve().parent.parent
if not (S/"EXP183").exists():
    S=Path("research/knowledge/evidence/scripts").resolve()
sys.path.insert(0,str(S/"EXP183"))
from arrays import inputs

REL=b"\xff\xff\x01\x00\x0a\x00moRelMgr_c"
ENV=b"\xff\xff\x01\x00\x0d\x00moEnvFolder_c"
TAG=re.compile(rb"\xff\xfe\xff")
TEMPLATE=struct.pack("<4d",1,0,0,1)
FLAG=bytes.fromhex("03000000ffffffff000000000000000001")


def fonts(b,c):
    low,high=b.find(REL),b.rfind(ENV)
    if low<0 or high<=low:
        return []
    acc=[]
    for m in TAG.finditer(b,low+len(REL),high):
        p=m.start()
        n=b[p+3]
        q=p+4+2*n
        e=q+(68 if c>=17000 else 64)
        if not 0<n<255 or e>high or b[q+32:q+64]!=TEMPLATE:
            continue
        try:s=b[p+4:q].decode("utf-16le")
        except UnicodeDecodeError:continue
        if not s.isprintable():
            continue
        size,v,j,k,flag,d=struct.unpack_from("<d4Id",b,q)
        if not (size==-1 or 1e-7<=size<=1) or v not in (0,10,12,14,24) or j or k or flag not in (0,2) or d not in (0,0.001,0.0015):
            continue
        if c>=17000 and struct.unpack_from("<I",b,q+64)[0]!=400:
            continue
        acc.append((p,e,flag,size,d))
    return acc


def pair(b,p,end):
    if p<0 or p+12>end:
        return None
    f,a,g,d=struct.unpack_from("<HfHf",b,p)
    return (f,g)if f<=2 and g<=2 and a==d==-1 else None


def main(root,maps,scope,output):
    selected=defaultdict(set)
    if scope.name!="-":
        for h,c,i,a,z in json.loads(lzma.decompress(scope.read_bytes())):
            selected[h,i].add((a,z))
    counts=Counter()
    flags=Counter()
    by=defaultdict(Counter)
    records=[]
    for f in inputs(root,maps):
        for s in f["streams"]:
            if s["type"]!="Config-N":continue
            c,h,b=f["version"],f["sha"],s["data"]
            found=fonts(b,c)
            for l,r in zip(found,found[1:]):
                _,a,lf,lh,ld=l
                z,_,rf,rh,rd=r
                if a>=z or selected and (a,z)not in selected.get((h,s["id"]),()):
                    continue
                d=z-a
                counts["bounded"]+=1
                k=z-12
                uses=[]
                if k>=a and (g:=pair(b,k,z))is not None:
                    t,u=g
                    counts["pair"]+=1
                    counts["pairCoversGap"]+=k==a
                    counts["matchesPreviousFontFlag"]+=t==lf and u==lf
                    counts["matchesFollowingFontFlag"]+=t==rf and u==rf
                    counts["pairFirstMatchesPrevious"]+=t==lf
                    counts["pairFirstMatchesFollowing"]+=t==rf
                    controls=sum(pair(b,k+j,len(b))is not None for j in (-4,-2,2,4) if k+j>=a)
                    counts["pairShifted"]+=controls
                    flags[str(t)+","+str(u)]+=1
                    uses.append([k,z,"twoWordScalarPairs",t,u,controls])
                    by[c]["pairs"]+=1
                if d==17 and b[a:z]==FLAG or d==19 and b[a:z]==b"\0\0"+FLAG:
                    counts["fixedPacket"]+=1
                    by[c]["width"+str(d)]+=1
                    uses.append([a,z,"fixedPacket"+str(d)])
                if uses:
                    records.append(dict(file=h,stream=s["id"],code=c,left=a,right=z,width=d,uses=uses))
    print(json.dumps(dict(counts=counts,flagPairs=flags,byCode=by),sort_keys=True))
    output.write_text(json.dumps(dict(counts=counts,flagPairs=flags,byCode=by,
                                     rows=sorted(records,key=lambda r:(r["file"],r["stream"],r["left"]))),
                                 sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":main(*map(Path,sys.argv[1:]))
