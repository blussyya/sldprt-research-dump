"""Read candidate segment points privately for the native trim comparisons."""
from collections import defaultdict
from pathlib import Path
import json
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(S/f"EXP{n}") for n in (183,192,203)]
from arrays import arrays,inputs,u16
from feature_nodes import candidates,features_tag,xml
from virtual import recover


def options(b,row,key,kind):
    points=[struct.unpack_from("<2d",b,x[3]+2) for x in row[2]]
    selected=[]
    for j,e in enumerate(row[3 if kind=="line" else 4]):
        _,start,end,data,*_=e
        p,segment=struct.unpack_from("<2I",b,start)
        if key not in (p,segment):
            continue
        a,z=struct.unpack_from("<2H",b,data)
        if kind=="line":
            selected.append([j,p,segment,[[*points[a],0],[*points[z],0]]])
        else:
            centre=u16(b,end)
            selected.append([kind,j,p,segment,[points[a],points[z]],points[centre]])
    return selected


def main(root,maps,suffix,lines,arcs):
    G=defaultdict(list)
    for r in json.loads(suffix.read_text())["rows"]:
        G[r["file"],r["stream"]].append(r)
    pairs=[]
    circles=[]
    for f in inputs(root,maps):
        h,c=f["sha"],f["version"]
        if not any(key[0]==h for key in G):
            continue
        ss={s["type"]:s for s in f["streams"]}
        K={(int(q.get("id")),q.get("Name")):q.tag for q in xml(ss.get("KeyWords",ss.get("KeyWords__ZLB")))
           if q.get("id") and q.get("Name")}
        for s in f["streams"]:
            i,b=s["id"],s["data"]
            found=G.pop((h,i),[])
            if not found:
                continue
            F={j:(a,z,K[j,n]) for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in K}
            initial=list(arrays(b,c))
            supplemental,_=recover(b,c,initial)
            A=initial+[q[0] for q in supplemental]
            for r in found:
                sketch,nxt=r["sketch"],r["nextExtrusion"]
                a,_,t=F[sketch]
                z,_,t2=F[nxt]
                assert t=="Sketch" and t2=="Extrusion" and z==r["nextTag"]
                body,=[q for q in A if a<q[0]<q[1]<r["start"]]
                if r["form"]==532:
                    assert sketch==149 and nxt==161 and r["firstKey"]==r["lastKey"]
                    O=options(b,body,r["firstKey"],"arc")
                    assert len(O)==1
                    circles.append(dict(h=h[:8],i=i,feature=sketch,start=r["start"],firstKey=r["firstKey"],
                                        arrays=[dict(choices=O)]))
                else:
                    assert sketch==51 and nxt==61
                    pair=[]
                    for label,p in (("first",r["start"]),("last",r["nextTag"]-18)):
                        k=r[label+"Key"]
                        O=options(b,body,k,"line")
                        assert O
                        pair.append(dict(file=h,stream=i,code=c,sketch=sketch,extrude=nxt,segment=k,
                                         reference=p,choices=O))
                    pairs.append(pair)
    assert not G
    lines.write_text(json.dumps(pairs,separators=(",",":"))+"\n")
    arcs.write_text(json.dumps(circles,separators=(",",":"))+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
