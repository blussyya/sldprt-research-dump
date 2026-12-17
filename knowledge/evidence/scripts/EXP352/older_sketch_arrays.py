"""EXP-352. Read the older counted sketch grammar in Config-N."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import CLASS,MINUS,inputs,u16,u32

MARK=bytes.fromhex('ffff070001')
MARKER=re.compile(re.escape(MARK))
VALUE=struct.pack('<d',-1)
SILHOUETTE=bytes.fromhex('ffff01001000')+b'moCompSilhEdge_c'
NAMES={b'sgLineHandle':'line',b'sgArcHandle':'arc',b'sgEntHandle':'other'}


def ref(b,p,c,stop):
    # 3400 stores a four-byte field after each non-null handle's slot.
    if p+2>stop:
        return None
    k=u16(b,p)
    here=p+2
    name=None
    if k==0:
        return None,None,here
    if k==65535:
        if p+6>stop or u16(b,p+2)!=1:
            return None
        size=u16(b,p+4)
        here=p+6+size
        name=NAMES.get(b[p+6:here])
        if name is None:
            return None
    elif not 0x8000<=k<65535:
        return None
    z=here+(2 if c==1950 else 6)
    if z>stop:
        return None
    return [p,z,k,name,u16(b,here)],k,z


def point(b,a,c,stop):
    if not b.startswith(MARK,a+10):
        return None
    start=a+(51 if c==1950 else 52)
    candidates=[]
    for q in range(start,min(stop-65,start+1001)):
        if u16(b,q) not in (30,31):
            continue
        xy=struct.unpack_from('<2d',b,q+2)
        if not all(math.isfinite(t) and abs(t)<100 and (not t or abs(t)>=1e-50) for t in xy):
            continue
        p=q+22
        refs=[]
        for _ in range(2):
            r=ref(b,p,c,stop)
            if r is None:
                break
            row, _, p=r
            if row is not None:
                refs.append(row)
        else:
            z=p+42
            if z<=stop and b[p+2:p+6]==MINUS:
                candidates.append((a,q,z,refs))
    return candidates[0] if len(candidates)==1 else None


def segment(b,a,c,stop,arc):
    if not b.startswith(MARK,a+10):
        return None
    start=a+(51 if c==1950 else 52)
    rows=[]
    for q in range(start,min(stop-15,start+1001)):
        if not b.startswith(VALUE,q+8):
            continue
        z=q+16
        l,r=struct.unpack_from('<2H',b,q)
        mid=None
        if arc:
            if z+22>stop or b[z+6:z+22]!=MINUS*4:
                continue
            mid=u16(b,z+4)
            z+=22
        if z<=stop:
            rows.append((a,q,z,l,r,mid))
    return rows[0] if len(rows)==1 else None


def last_silhouette(b,a,points):
    # The long object reaches past the ordinary segment search window.
    if not b.startswith(SILHOUETTE,a+43):
        return None
    rows=[]
    for hit in re.finditer(re.escape(VALUE),b[a+51:a+8192]):
        q=a+51+hit.start()-8
        l,r=struct.unpack_from('<2H',b,q)
        z=q+16
        if max(l,r)<points and l!=r and b[q+4:q+8]==bytes(4) and b[z:z+12]==bytes(12):
            rows.append((a,q,z,l,r,None))
    return rows[0] if len(rows)==1 else None


def group(b,a,c,marks):
    p=a+4
    n=u32(b,a)
    if not 1<=n<=len(marks):
        return None

    def last(a):
        j=bisect_right(marks,a+10)
        return min(marks[j]-10 if j<len(marks) else len(b),a+1200)

    points,lines,arcs=[],[],[]
    for _ in range(n):
        q=point(b,p,c,last(p))
        if q is None:
            return None
        points.append(q)
        p=q[2]
    if p+4>len(b):
        return None
    n=u32(b,p)
    p+=4
    if n>len(marks):
        return None
    for i in range(n):
        q=segment(b,p,c,last(p),False)
        if q is None and c==3400 and i==n-1:
            q=last_silhouette(b,p,len(points))
        if q is None:
            return None
        lines.append(q)
        p=q[2]
    if p+12>len(b) or b[p:p+8]!=bytes(8):
        return None
    n=u32(b,p+8)
    if n>len(marks):
        return None
    p+=12
    for _ in range(n):
        q=segment(b,p,c,last(p),True)
        if q is None:
            return None
        arcs.append(q)
        p=q[2]
    return p,points,lines,arcs


def verify(b,points,lines,arcs,c):
    geom=[struct.unpack_from('<2d',b,p+2) for _,p,_,_ in points]
    uses,centres=Counter(),Counter()
    lookup=[defaultdict(set),defaultdict(set)]
    for k,segments in enumerate((lines,arcs)):
        for i,(_,p,_,l,r,mid) in enumerate(segments):
            c['extendedSilhouetteSegments']+=b.startswith(SILHOUETTE,segments[i][0]+43)
            c['endpointsChecked']+=2
            c['endpointsOutOfRange']+=(l>=len(points))+(r>=len(points))
            c['oneBasedEndpointsOutOfRange']+=(not 1<=l<=len(points))+(not 1<=r<=len(points))
            for v in (l,r):
                lookup[k][v].add(i)
            if mid is not None:
                c['centresChecked']+=1
                c['centresOutOfRange']+=mid>=len(points)
                centres[mid]+=1
                if l!=r and max(l,r,mid)<len(points):
                    c['openArcRadiusChecks']+=1
                    c['equalRadii']+=abs(math.dist(geom[l],geom[mid])-math.dist(geom[r],geom[mid]))<=1e-9
            if max(l,r,mid or 0)<len(points):
                uses.update((l,r))
                if mid is not None:
                    uses[mid]+=1
    for j,(_,p,_,handles) in enumerate(points):
        c['useWordExact']+=u16(b,p+20)==uses[j]
        for t,z,tag,explicit,k in handles:
            c['handles']+=1
            tests=[k in a[j] for a in lookup]
            c['handleMatchesAtLeastOneSlot']+=any(tests)
            c['handleMatchesBothSlots']+=all(tests)
            c['oneBasedHandleMatches']+=any(k-1 in a[j] for a in lookup)
            c['explicitHandleTypesChecked']+=explicit in ('line','arc')
            if explicit in ('line','arc'):
                c['explicitHandleTypeMatches']+=tests[explicit=='arc']


def main(root,maps,dest):
    c=defaultdict(Counter)
    out=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if code not in (1950,3400):
            continue
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data'];stat=c[code]
            marks=[m.start() for m in MARKER.finditer(b)]
            last=0
            for marker in marks:
                a=marker-14
                if a<last or a<2:
                    continue
                literal=b[a-len(CLASS):a]==CLASS
                if not literal and not 0x8000<=u16(b,a-2)<65535:
                    continue
                stat['possibleListStarts']+=1
                r=group(b,a,code,marks)
                if r is None:
                    continue
                z,pts,lines,arcs=r
                verify(b,pts,lines,arcs,stat)
                stat['sketchLists']+=1
                stat['literalStarts']+=literal
                stat['points']+=len(pts)
                stat['lines']+=len(lines)
                stat['arcs']+=len(arcs)
                last=z
                out.append([d,s['id'],code,a,z,pts,lines,arcs])
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for stat in c.values():
        total.update(stat)
    print(json.dumps(dict(totals=total,byCode=c,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
