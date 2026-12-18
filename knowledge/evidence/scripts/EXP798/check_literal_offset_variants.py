"""EXP-798. Check literal offset dimensions and counted relation lists across save codes."""
from collections import Counter
import json
import math
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP530'))
from extended_sketch_dimensions import arrays,dim,inputs,recover,u16,u32

END=0xffffffff
BAR=1e-9
ANCHOR=b'\xff\xff\x01\x00\x0d\x00sgSkOffsetDim'
ORIGINAL={'ca465363','27377fd2','41b71219'}

def relation(b,p,c,arity,ed):
    assert u32(b,p+8)==END
    o,=tuple(i for i in (26,28,29) if 1<=u32(b,p+i)<=85 and u16(b,p+i+4)==2)
    q=p+o+(16 if o==26 else 14);h=[]
    for _ in range(arity):
        t=u16(b,q);repo=q
        q+=2
        name=None
        if t==65535:
            schema,n=struct.unpack_from('<HH',b,q)
            assert schema==1 and 0<n<=64
            name=b[q+4:q+4+n].decode('ascii')
            assert re.fullmatch(r'sg[A-Za-z_0-9]*Handle[A-Za-z_0-9]*',name)
            q+=4+n
        else:
            assert t>=0x8000
        slot,cmp=struct.unpack_from('<HI',b,q)
        assert cmp==END or 0<=cmp<=65535
        if c>=7000: assert u32(b,q+6)==0
        q+=10 if c>=7000 else 6
        h.append([repo,t,slot,cmp,name])
    q+={1:0,2:40,3:6}[arity]
    assert q<=ed
    return q,u32(b,p+o),h


def offsets(b,R,D,G,c):
    _,_,P,L,A,_=R
    xy=[struct.unpack_from('<2d',b,p[3]+2) for p in P]
    line=[struct.unpack_from('<HH',b,p[3]) for p in L]
    arc=[(u16(b,p[2]),struct.unpack_from('<HH',b,p[3])) for p in A]
    sb=Counter()
    seen=[]
    def get(kind,i):
        if kind=='arc':
            if not 0<=i<len(arc):return None
            a,l=arc[i]
            if max(a,*l)>=len(xy):return None
            return [xy[a],*(xy[x] for x in l)]
        if not 0<=i<len(line):return None
        if max(line[i])>=len(xy):return None
        return [xy[x] for x in line[i]]
    def geo(kind,a,z,dist):
        U,V=get(kind,a),get(kind,z)
        if not U or not V:return math.inf
        if kind=='line':
            A,B=U
            u,v=(x-y for x,y in zip(B,A))
            w=math.hypot(u,v)
            if w<=BAR:return math.inf
            q,r=(((x[0]-A[0])*v-(x[1]-A[1])*u)/w for x in V)
            return max(abs(q-r),abs(abs(q)-dist),abs(abs(r)-dist))
        return max(math.dist(U[0],V[0]), *(abs(abs(math.dist(U[0],x)-math.dist(V[0],y))-dist)
                       for x,y in zip(U[1:],V[1:])))
    for p,q,k,H in G[1][2]:
        if k!=47:continue
        sb['rows47']+=1
        if not D:continue
        offsets=[(v,abs(struct.unpack_from('<d',b,v)[0])) for v in D]
        offsets=[(v,d) for v,d in offsets if d>BAR]
        aa,zz=[x[2] for x in H]
        cand=[(kind,v,dist,geo(kind,aa,zz,dist)) for kind in ('line','arc') for v,dist in offsets]
        ok=[x for x in cand if x[-1]<=BAR]
        sb['geometry']+=bool(ok)
        sb['ambiguous']+=len(ok)>1
        plus=any(geo(kind,aa,zz+1,dist)<=BAR for kind,v,dist,_ in cand)
        minus=any(geo(kind,aa,zz-1,dist)<=BAR for kind,v,dist,_ in cand)
        sb['geometryShiftPlus']+=plus
        sb['geometryShiftMinus']+=minus
        sb['isolatedByShiftControls']+=bool(ok) and not plus and not minus
        if ok:
            seen.append([p,q,aa,zz,ok,plus,minus])
    return sb,seen


def lists(b,p,c,stop):
    g=[]
    for ar in (1,2,3):
        start=p;n=u16(b,p);p+=2
        assert n<=100
        rows=[]
        for j in range(n):
            e,k,H=relation(b,p,c,ar,stop)
            rows.append([p,e,k,H]);p=e
        g.append([start,p,rows])
    assert b[p:p+10]==bytes(10) and u16(b,p+10)>=0x8000
    assert p+12<=stop
    assert sum(len(y) for _,_,y in g)>0
    return g,p

def fields_for(d,i,b,D,G,end,c):
    out=[]
    add=lambda x,y,k:out.append([d,i,x,y,k])
    for r in D:
        add(r,r+8,'sketch.offsetDistanceMetres')
    for lo,hi,rows in G:
        add(lo,lo+2,'sketch.relationCount')
        for a,z,k,H in rows:
            o,=tuple(x for x in (26,28,29) if u32(b,a+x)==k and u16(b,a+x+4)==2)
            add(a,a+o,'sketch.relationHeaderUnknown')
            add(a+o,a+o+4,'sketch.relationKind')
            add(a+o+4,H[0][0],'sketch.relationDispatchUnknown')
            stop=None
            for p,t,slot,cmp,name in H:
                width=0 if name is None else 4+len(name)
                add(p,p+2+width,'sketch.relationHandleClass')
                q=p+2+width
                add(q,q+2,'sketch.relationHandleSlot')
                add(q+2,q+6,'sketch.relationHandleSentinel' if cmp==END else 'sketch.relationHandleCompanionUnknown')
                stop=q+(10 if c>=7000 else 6)
                if stop>q+6:
                    add(q+6,stop,'sketch.relationHandleTailUnknown')
            if stop<z:
                add(stop,z,'sketch.relationBodyTailUnknown')
    add(end,end+10,'sketch.relationListTrailerUnknown')
    return out


def main(root,maps,dest,corpus='heldOut'):
    T=Counter()
    F=Counter()
    rows=[]
    fields=[]
    seen=set()
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        if d in seen:
            continue
        seen.add(d)
        for s in f['streams']:
            b=s['data']
            i=s['id']
            if s['type']!='Config-N-ResolvedFeatures' or ANCHOR not in b:
                continue
            A=list(arrays(b,c))
            ext,_=recover(b,c,A)
            X=sorted(A+[o[0] for o in ext])
            for lit in re.finditer(re.escape(ANCHOR),b):
                T['literal']+=1
                at=lit.start()
                try:
                    R=max((r for r in X if r[1]<at),key=lambda r:r[1])
                    stop=min((r[0] for r in X if r[0]>at),default=len(b))
                    assert at-R[1]<150000
                    p,o=dim(b,at,c,'measured')
                    assert o[6]=='sgSkOffsetDim' and o[7]==47
                    ds=[o[2]]
                    for _ in range(20):
                        try:
                            q,z=dim(b,p,c,'measured')
                            if z[7]!=47:
                                break
                        except (IndexError,AssertionError,ValueError,UnicodeError,struct.error):
                            break
                        ds.append(z[2])
                        p=q
                    G,end=lists(b,p,c,stop)
                    controls=0
                    for shift in (-2,2):
                        try:
                            _,other=lists(b,p+shift,c,stop)
                            controls+=other!=end
                        except (IndexError,AssertionError,ValueError,UnicodeError,struct.error):
                            controls+=1
                    qq,proof=offsets(b,R,ds,G,c)
                    T['closed']+=1
                    T['sameEndControlMisses']+=controls
                    T.update(qq)
                    T['closedWithoutProof']+=not qq['geometry']
                    H=[h for _,_,rs in G for _,_,_,HH in rs for h in HH if h[3]!=END]
                    rows.append([d,c,i,R[0],R[1],at,ds,p,end,[len(rs) for _,_,rs in G],qq,proof,len(H),controls])
                    if corpus=='original' and d in ORIGINAL and qq['geometry'] and controls==2:
                        fields.extend(fields_for(d,i,b,ds,G,end,c))
                except (IndexError,AssertionError,ValueError,UnicodeError,struct.error):
                    F[c]+=1
    T['parts']=len(seen)
    dest.write_text(json.dumps(dict(totals=T,byFailedCode=dict(F),rows=rows,fields=sorted(fields)),
                               indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:4]),*sys.argv[4:])
