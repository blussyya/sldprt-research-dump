"""EXP-350. Check point and segment arrays in the parent configuration stream."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import CLASS,MINUS,arrays,inputs,u16,u32


def points_and_use(b,item):
    a,z,points,lines,arcs,declared=item
    positions=[struct.unpack_from('<2d',b,r[3]+2) for r in points]
    assert all(math.isfinite(x) and math.isfinite(y) for x,y in positions)
    c=Counter(arrays=1,bytes=z-a,points=len(points),lines=len(lines),arcs=len(arcs),declarations=declared)
    slots=defaultdict(set)
    uses,centres=Counter(),Counter()
    fields=[]
    for _,start,end,data,tail,hs in points:
        p=start+45
        assert p+2<=tail and data>=tail
        fields.append([start,p,tail,data,end])
    for group,shape in ((lines,'lines'),(arcs,'arcs')):
        for i,(_,start,end,data,tail,_) in enumerate(group):
            l,r=struct.unpack_from('<2H',b,data)
            for index in (l,r):
                slots[index].add(i)
            c['endpoints']+=2
            c['endpointsOutOfRange']+=(l>=len(points))+(r>=len(points))
            c['oneBasedEndpointsOutOfRange']+=not 1<=l<=len(points)
            c['oneBasedEndpointsOutOfRange']+=not 1<=r<=len(points)
            c['lineEndsCoincide']+=shape=='lines' and l==r
            flag=u32(b,tail)&1
            c['lowBitSetSegments']+=flag
            if not flag:
                uses.update((l,r))
                c['unflaggedEndpointsOutOfRange']+=(l>=len(points))+(r>=len(points))
            if shape=='arcs':
                centre=u16(b,end)
                assert b[end+2:end+18]==MINUS*4
                c['arcCentresOutOfRange']+=centre>=len(points)
                if not flag:
                    centres[centre]+=1
                    uses[centre]+=1
                    c['unflaggedCentresOutOfRange']+=centre>=len(points)
                if max(l,r,centre)<len(points) and l!=r:
                    c['nonclosedArcs']+=1
                    rad=[math.dist(positions[x],positions[centre]) for x in (l,r)]
                    c['equalRadii']+=abs(rad[0]-rad[1])<=1e-9
                end+=20
            p=start+43
            assert p+2<=tail and data>=tail
            fields.append([start,p,tail,data,end])
    for i,point in enumerate(points):
        stored_uses=u16(b,point[3]+20)
        stored_centres=u16(b,point[2]-42)
        c['recordedUseSurplus']+=stored_uses>uses[i]
        c['recordedUseDeficit']+=stored_uses<uses[i]
        c['centreCountDisagrees']+=stored_centres!=centres[i]
        for h in point[-1]:
            c['pointHandles']+=1
            c['matchingZeroBasedSlots']+=h in slots[i]
            c['matchingOneBasedSlots']+=h-1 in slots[i]
    return c,fields


def main(root,maps,dest):
    out=[]
    c=defaultdict(Counter)
    for f in inputs(root,maps):
        code=f['version']
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            total=c[code]
            total['configStreams']+=1
            total['sketchDeclarations']+=b.count(CLASS)
            try:
                work=list(arrays(b,code))
            except (AssertionError,struct.error,IndexError):
                total['rejectedStreams']+=1
                continue
            total['streamsWithLists']+=bool(work)
            for item in work:
                a,z,pp,ll,aa,decl=item
                stat,fields=points_and_use(b,item)
                total.update(stat)
                out.append([f['sha'],s['id'],code,a,z,len(pp),len(ll),len(aa),fields])
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for x in c.values():
        total.update(x)
    print(json.dumps(dict(totals=total,byCode=c,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
