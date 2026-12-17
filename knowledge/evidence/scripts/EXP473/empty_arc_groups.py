"""Read longer null-end lines with alternate marks and empty arc groups."""
from pathlib import Path
from collections import Counter, defaultdict
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,192)]
from arrays import inputs, MARK, MINUS, ONE, candidates, u16, u32
from virtual import ATTR, SHARP, walk, proof

SEED=re.compile(MARK)
NEG=struct.pack('<d',-1)
NULL_END=b'\xff\xff'+MINUS+bytes(4)+NEG
EPS=1e-9


def options(b,code):
    marks=[m.start()-5 for m in SEED.finditer(b)
           if b[m.start()+26:m.start()+30]==MARK[-4:]]
    marks=sorted(set(marks)|{m.start() for m in ATTR.finditer(b)})
    out=defaultdict(list)
    extended=set()
    for p,stop in zip(marks,marks[1:]+[len(b)]):
        if p<14 or p+148>len(b):
            continue
        for r in candidates(b,p,stop,code):
            out[r[1]].append(r)
        for m in ONE.finditer(b,p+48,stop):
            if not u16(b,p+35) and m.start()!=p+48:
                break
            begin=m.end()
            d=begin+(8 if code>=11000 else 0)
            if b[begin:d]!=bytes(d-begin):
                continue
            if d+68<=stop and b[d+18:d+28]==SHARP:
                out[p-10].append(['x',p-10,d+68,d,m.start()-11,[]])
            if (code>=11000 and d+24<=stop and u32(b,m.start()-11)&1
                and b[d+2:d+20]==NULL_END):
                out[p-8].append(['s',p-8,d+24,d,m.start()-11,[]])
                extended.add((p-8,d+24))
    return out,extended


def checked_arrays(b,code,opts,extended):
    starts=sorted(p-4 for p,rows in opts.items() if any(r[0] in ('p','x') for r in rows))
    for a in starts:
        if a<2 or not 0x8000<=u16(b,a-2)<65535 or u16(b,a+2):
            continue
        n=u16(b,a)
        if not 2<=n<=3000 or not any(a<p<a+4096*n for p,_ in extended):
            continue
        passed=[]
        for x,points in walk(b,opts,a+4,n,'point'):
            if x+6>len(b):
                continue
            if not 1<=u16(b,x)<=3000:
                continue
            for y,lines in walk(b,opts,x+6,u16(b,x),'line'):
                new=[r for r in lines if (r[1],r[2]) in extended]
                if not new or y+12>len(b) or b[y:y+6]!=bytes(6) or not 0<=u16(b,y+6)<=3000:
                    continue
                for z,arcs in walk(b,opts,y+12,u16(b,y+6),'arc'):
                    shape=(a,z,points,lines,arcs,False)
                    checked=proof(b,code,shape)
                    if checked is not None:
                        passed.append((shape,new,checked[0]))
        if len(passed)==1:
            yield passed[0]


def corner_checks(b,shape):
    _,_,points,lines,arcs,_=shape
    xy=[struct.unpack_from('<dd',b,p+2) for _,_,_,p,_,_ in points]
    line=[struct.unpack_from('<HH',b,r[3]) for r in lines if not u32(b,r[4])&1]
    arc=[struct.unpack_from('<HH',b,r[3]) for r in arcs if not u32(b,r[4])&1]
    sub=lambda a,b:(a[0]-b[0],a[1]-b[1])
    cross=lambda a,b:a[0]*b[1]-a[1]*b[0]
    result=[]
    for index,(kind,_,_,data,_,_) in enumerate(points):
        if kind!='x':
            continue
        q=struct.unpack_from('<4d',b,data+32)
        found=[tuple(i for i,t in enumerate(xy) if t==v) for v in (q[:2],q[2:])]
        if any(len(choices)!=1 for choices in found):
            continue
        u,v=[x[0] for x in found]
        joins=[j for j,pair in enumerate(arc) if set(pair)=={u,v}]
        left=[pair for pair in line if u in pair]
        right=[pair for pair in line if v in pair]
        errors=[]
        for e in left:
            a,z=[xy[i] for i in e]
            x=sub(z,a)
            for f in right:
                p,q=[xy[i] for i in f]
                y=sub(q,p)
                det=cross(x,y)
                if abs(det)<=math.hypot(*x)*math.hypot(*y)*1e-12:
                    continue
                t=cross(sub(p,a),y)/det
                errors.append(math.dist(xy[index],(a[0]+t*x[0],a[1]+t*x[1])))
        result.append([index,data,u,v,len(joins),len(errors),
                       min(errors) if errors else None])
    return result


def pack(r):
    kind,a,z,data,flag,_=r
    return [kind,a,z,data,flag]


def main(root,maps):
    counts=Counter()
    out=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        counts['files']+=1
        for st in f['streams']:
            if st['type']!='Config-N-ResolvedFeatures':
                continue
            counts['streams']+=1
            b=st['data']
            if code<11000 or NULL_END not in b:
                continue
            opts,new=options(b,code)
            if not new:
                continue
            counts['candidateLines']+=len(new)
            counts['code'+str(code)+'Candidates']+=len(new)
            for shape,extended,g in checked_arrays(b,code,opts,new):
                a,z,points,lines,arcs,_=shape
                evidence=corner_checks(b,shape)
                g['exactPairs']=len(evidence)
                g['uniqueArcs']=sum(r[4]==1 for r in evidence)
                g['cornerIntersections']=sum(r[-1] is not None and r[-1]<=EPS for r in evidence)
                g['longNullLines']=len(extended)
                counts.update(g)
                counts['arraysWithoutArcs']+=not arcs
                counts['code'+str(code)+'Accepted']+=g['longNullLines']
                out.append([d,code,st['id'],a,z,len(points),len(lines),len(arcs),
                            list(map(pack,extended)),dict(g)])
    return dict(counts=counts,ranges=sorted(out))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
