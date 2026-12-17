"""EXP-507. Compare sketch trailer words with preceding point and line IDs."""
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import math
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,192)]
from arrays import arrays,inputs,u32
from virtual import recover


def read(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def ids(b, rows, skip, g, name):
    valid=[]
    for row in rows:
        val=u32(b,row[1]+skip)
        if val in (0,0xffffffff):
            g[name+'AbsentID']+=1
        else:
            valid.append(val)
    return valid


def directions(b, points, lines):
    positions=[struct.unpack_from('<2d',b,row[3]+2) for row in points]
    out={}
    for i,l in enumerate(lines):
        a,z=struct.unpack_from('<2H',b,l[3])
        if max(a,z)>=len(positions):
            continue
        v=tuple(positions[z][j]-positions[a][j] for j in (0,1))
        length=math.hypot(*v)
        if length:
            out[i]=tuple(x/length for x in v)
    return out


def compare_pairs(b, group, points, lines, g):
    directions_by_slot=directions(b,points,lines)
    line_ids={u32(b,row[1]+4):directions_by_slot[i] for i,row in enumerate(lines)
              if i in directions_by_slot}
    for a,z,typ,off,handles,special in group[1]:
        if not special:
            continue
        g['pairs']+=1
        g['sameClassTag']+=handles[0][0]==handles[1][0]
        u,v=(r[1] for r in handles)
        for name, vectors in (
            ('lineSlots',(directions_by_slot.get(u),directions_by_slot.get(v))),
            ('shiftedSlots',(directions_by_slot.get(u),directions_by_slot.get(v+1))),
            ('storedLineIds',(line_ids.get(u),line_ids.get(v))),
        ):
            if all(vectors):
                x,y=vectors
                g[name+'Compared']+=1
                g[name+'Parallel']+=abs(x[0]*y[1]-x[1]*y[0])<=1e-9


def report(root,maps,footers,relations):
    ends=defaultdict(dict)
    for d,i,c,a,z,_,_,_ in read(footers)['lists']:
        ends[d,i][a]=z
    scopes=defaultdict(list)
    for row in read(relations)['ranges']:
        scopes[row[0],row[1]].append(row)
    counts=defaultdict(Counter)
    results=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        for s in f['streams']:
            i,b=s['id'],s['data']
            if not (taken:=scopes.pop((d,i),[])):
                continue
            own=ends.pop((d,i))
            basic=list(arrays(b,code))
            other,_=recover(b,code,basic)
            sketches=sorted(basic+[row[0] for row in other],key=lambda r:r[1])
            ordered=[row[1] for row in sketches]
            g=counts[code]
            for sha,sid,c,start,next_offset,lists,_,_ in taken:
                t=own[next_offset]
                q=bisect_left(ordered,start)-1
                assert q>=0
                a,z,points,lines,_,_=sketches[q]
                pp=ids(b,points,6,g,'point')
                ll=ids(b,lines,4,g,'line')
                pvalue,lvalue=struct.unpack_from('<2I',b,t+20)
                assert pp and ll
                dp=pvalue-max(pp)
                dl=lvalue-max(ll)
                g['lists']+=1
                g['pointDelta'+str(dp)]+=1
                g['lineDelta'+str(dl)]+=1
                if q>0:
                    _,_,other_p,other_l,_,_=sketches[q-1]
                    other_line_ids=ids(b,other_l,4,Counter(),'line')
                    if other_line_ids:
                        g['precedingRunnerUpCompared']+=1
                        g['precedingRunnerUpLineExact']+=lvalue-max(other_line_ids)==1
                compare_pairs(b,lists,points,lines,g)
                results.append([d,i,code,start,t,a,z,len(pp),len(ll),dp,dl])
    assert not scopes and not ends
    totals=sum(counts.values(),Counter())
    return dict(totals=totals,byCode=counts,lists=sorted(results))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
