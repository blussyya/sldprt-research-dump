from collections import Counter, defaultdict
from pathlib import Path
import json
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f"EXP{n}")for n in (183,203,266,562,567)]
from arrays import inputs
from feature_nodes import xml
from naming_frames import LINK, anchor_links, copied_links
from short_reference_prefixes import body_width, component
from standalone_topology_prefixes import first_name, prefix

def main(root,maps,source,dest):
    C=Counter()
    G=defaultdict(list)
    for h,i,c,a,z,n,r in json.load(source.open())["rows"]:G[h,i].append((c,a,z,n,r))
    out=[]
    for f in inputs(root,maps):
        h=f["sha"]
        key=next((s for s in f["streams"] if s["type"] in ("KeyWords","KeyWords__ZLB")),None)
        if key is None:
            continue
        try: known={int(r.get("id"))for r in xml(key) if r.get("id") and r.get("Name")}
        except (TypeError,ValueError,AssertionError):continue
        for s in f["streams"]:
            rr=G.get((h,s["id"]))
            if not rr:continue
            b=s["data"]
            check,original=anchor_links(b,known)
            copies=copied_links(b,check,original)
            for c,a,z,n,r in rr:
                if n!=88:continue
                p=z+body_width(c)+5
                assert prefix(b,p) and component(b,p,body_width(c))==z+2
                first=first_name(b,p+38,known)
                upstream=a-12 if a<z-88 else None
                if upstream not in copies:
                    choices=[l for l in copies if 0<=z-88-(l+12)<=128]
                    upstream=max(choices,default=None)
                old=LINK.unpack_from(b,upstream)[2]if upstream is not None else None
                new=first[-2]if first else None
                C["records"]+=1
                C["earlierName"]+=old is not None
                C["laterName"]+=new is not None
                C["sameName"]+=old is not None and old==new
                if old is None and new is None:continue
                out.append(dict(file=h,stream=s["id"],code=c,start=z-88,scalar=z-10,
                                innerTag=z,earlierOwner=old,laterOwner=new))
    dest.write_text(json.dumps(dict(counts=C,rows=out),sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(C))

if __name__=="__main__":main(*map(Path,sys.argv[1:]))
