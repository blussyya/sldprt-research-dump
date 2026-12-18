"""EXP-796. Read the sketch relation table with archive handle companion words."""
from collections import Counter
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP530'))
from extended_sketch_dimensions import arrays, dim, inputs, u16, u32

BAR=1e-9
NONE=0xffffffff


def read_relation(b,p,arity):
    assert u32(b,p+8)==NONE
    off=29
    kind=u32(b,p+off)
    assert 1<=kind<=85 and u16(b,p+off+4)==2
    q=p+43
    h=[]
    for _ in range(arity):
        tag,slot,companion,tail=struct.unpack_from('<HHII',b,q)
        assert 0x8000<=tag<0xffff and tail==0
        h.append((q,tag,slot,companion))
        q+=12
    end=q+{1:0,2:40,3:6}[arity]
    if arity==2:
        assert b[q:q+6]==bytes(6) and b[q+8:q+16]==bytes([255])*8 and b[q+16:end]==bytes(24)
    else:
        assert b[q:end]==bytes(end-q)
    return end,kind,h


def parse(b,z):
    p=z+30
    value=None
    dimension_counts=[]
    for _ in range(4):
        n=u16(b,p)
        assert n<=1500
        dimension_counts.append(n)
        p+=2
        for _ in range(n):
            p,d=dim(b,p,18000,'measured')
            if d[6]=='sgSkOffsetDim':
                assert value is None and d[7]==47
                value=d[2]
    assert value is not None and dimension_counts==[1,14,0,1]
    groups=[]
    for arity in (1,2,3):
        start=p
        n=u16(b,p)
        p+=2
        rows=[]
        for j in range(n):
            q,k,h=read_relation(b,p,arity)
            rows.append((p,q,k,h))
            p=q
        groups.append((start,p,rows))
    assert b[p:p+10]==bytes(10) and u16(b,p+10)>=0x8000
    assert u16(b,p+12)==4 and b[p+14:p+20]==bytes.fromhex('ffff01001400')
    assert b[p+20:p+40]==b'moDisplayRadialDim_c'
    return value,p,groups


def check_geometry(b,pts,ln,ar,groups,value):
    xy=[struct.unpack_from('<dd',b,q[3]+2) for q in pts]
    L=[tuple(struct.unpack_from('<HH',b,q[3])) for q in ln]
    A=[(u16(b,q[2]),tuple(struct.unpack_from('<HH',b,q[3]))) for q in ar]
    scalar,=struct.unpack_from('<d',b,value)
    assert scalar==0.002
    T=Counter()
    errors=[]
    tested=[]
    line_tag=groups[0][2][0][3][0][1]
    arcs={h[0][1] for _,_,k,h in groups[1][2] if k==6}
    arc_tag,=arcs
    points={h[2][1] for _,_,k,h in groups[2][2] if k==13}
    point_tag,=points
    assert len({line_tag,arc_tag,point_tag})==3

    def vec(a,z):
        return tuple(y-x for x,y in zip(xy[a],xy[z]))

    def len2(a,z):
        return math.dist(xy[a],xy[z])

    def site(p,line):
        a,z=L[line]
        dx,dy=vec(a,z)
        px,py=vec(a,p)
        return (dx*py-dy*px)/math.hypot(dx,dy)

    def offset(tag,a,z,gap):
        if tag==line_tag and 0<=z<len(L):
            x,y=(site(p,a) for p in L[z])
            return max(abs(x-y),abs(abs(x)-gap),abs(abs(y)-gap))
        if tag==arc_tag and 0<=z<len(A):
            ca,ea=A[a]
            cz,ez=A[z]
            return max(len2(ca,cz),
                       *(abs(abs(len2(ca,x)-len2(cz,y))-gap) for x,y in zip(ea,ez)))
        return math.inf

    for arity,(_,_,rows) in enumerate(groups,1):
        for p,q,k,H in rows:
            tags=tuple(h[1] for h in H)
            ids=tuple(h[2] for h in H)
            if k==47 and arity==2:
                t,w=tags
                a,z=ids
                assert t==w and t in (line_tag,arc_tag)
                e=offset(t,a,z,scalar)
                assert e<=BAR
                controls=(offset(t,a,z,scalar+1e-6),offset(t,a,z+1,scalar),
                          offset(t,a,z-1,scalar))
                assert min(controls)>BAR
                T['offsetLinePairs' if t==line_tag else 'offsetArcPairs']+=1
                T['offsetControlsRejected']+=len(controls)
                tested.append([p,k,e])
                errors.append(e)
            if k==6 and arity==2:
                a,z=ids
                assert tags==(arc_tag,line_tag)
                centre,ends=A[a]
                radius=len2(centre,ends[0])
                e=abs(abs(site(centre,z))-radius)
                assert e<=BAR and len(set(ends)&set(L[z]))==1
                assert abs(abs(site(centre,z))-(radius+1e-6))>BAR
                T['tangentPairs']+=1
                tested.append([p,k,e])
                errors.append(e)
            if k==13 and arity==3:
                a,z,pt=ids
                assert tags==(line_tag,line_tag,point_tag)
                e=max(abs(site(pt,a)),abs(site(pt,z)))
                assert e<=BAR and pt not in L[a] and pt not in L[z]
                assert abs(site(pt+1,a))>BAR or abs(site(pt+1,z))>BAR
                T['extendedLineIntersections']+=1
                tested.append([p,k,e])
                errors.append(e)
    return T,tested,max(errors)


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]=='c613782b')
    d=f['sha'][:8]
    assert f['version']==18000
    rows=[]
    fields=[]
    totals=Counter()
    for i in (12,18,24,30):
        b=next(s['data'] for s in f['streams'] if s['id']==i)
        a,z,P,L,A,_=next(o for o in arrays(b,18000) if o[0]==12244)
        value,p,groups=parse(b,z)
        assert (value,p)==(21964,28151)
        add=lambda x,y,k:fields.append([d,i,x,y,k])
        add(value,value+8,'sketch.offsetDistanceMetres')
        T,tested,error=check_geometry(b,P,L,A,groups,value)
        assert tuple(len(rs) for _,_,rs in groups)==(10,49,4)
        for start,end,items in groups:
            add(start,start+2,'sketch.relationCount')
            for x,y,k,H in items:
                add(x,x+29,'sketch.relationHeaderUnknown')
                add(x+29,x+33,'sketch.relationKind')
                add(x+33,x+43,'sketch.relationDispatchUnknown')
                for r,cls,slot,saved in H:
                    add(r,r+2,'sketch.relationHandleClass')
                    add(r+2,r+4,'sketch.relationHandleSlot')
                    add(r+4,r+8,'sketch.relationHandleSentinel' if saved==NONE else 'sketch.relationHandleCompanionUnknown')
                    add(r+8,r+12,'sketch.relationHandleTailUnknown')
                    T['handleCompanionNotSentinel']+=saved!=NONE
                tail=H[-1][0]+12
                if y>tail:
                    add(tail,y,'sketch.relationBodyTailUnknown')
        assert T['handleCompanionNotSentinel']==9
        add(p,p+10,'sketch.relationListTrailerUnknown')
        totals.update(T)
        rows.append([i,a,z,value,p,[len(rs) for _,_,rs in groups],error,tested])
    assert totals['offsetLinePairs']==totals['offsetArcPairs']==16
    assert totals['tangentPairs']==32 and totals['extendedLineIntersections']==16
    dest.write_text(json.dumps(dict(id=d,save=18000,counts=totals,rows=rows,fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
