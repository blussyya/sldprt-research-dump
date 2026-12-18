"""EXP-802. Predict two offset loops and the first extrusion's analytic faces."""
from collections import Counter,defaultdict
import json
import math
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'EXP796'),str(BASE/'EXP790')]
from read_offset_relation_lists import arrays,inputs,parse,u16
from verify_template_radii import read_parameter,tag
from names import candidates,features_tag

BAR=1e-9
ANG=1e-10


def roots(root,maps):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]=='c613782b')
    d=f['sha'][:8]
    bank={}
    spans=[]
    for i in (12,18,24,30):
        s=next(s for s in f['streams'] if s['id']==i)
        b=s['data']
        a,z,P,L,A,_=next(r for r in arrays(b,18000) if r[0]==12244)
        _,_,G=parse(b,z)
        line=G[0][2][0][3][0][1]
        arc,={h[0][1] for _,_,k,h in G[1][2] if k==6}
        src=[]
        for _,_,k,H in G[1][2]:
            if k!=47:
                continue
            for q,t,slot,rel in H:
                assert rel==0xffffffff and t in (line,arc)
                seq=L if t==line else A
                r=seq[slot]
                start,stop=struct.unpack_from('<HH',b,r[3])
                src.append((start,stop,None if t==line else u16(b,r[2])))
        assert len(src)==len(set(src))==16
        prior=b.index(tag('moSketchChain_c'))+len(tag('moSketchChain_c'))
        mark=(prior+325,prior+361)
        assert mark==(35303,35339)
        T1,T2=(struct.unpack_from('<3d',b,q) for q in mark)
        assert T1==T2 and T1[2]==0
        assert all(struct.unpack_from('<d',b,q+24)[0]==1 for q in mark)
        views=(28991,29039,29063,30652,32095)
        assert all(b[q:q+24]==b[mark[0]:mark[0]+24] for q in views)

        p=b.index(tag('moExtrusion_c'),mark[1])+len(tag('moExtrusion_c'))
        feature,=[r for r in candidates(b,features_tag(b)) if r[0]==p]
        assert feature[2]==57
        end=min(r[0] for r in candidates(b,features_tag(b)) if r[0]>p)
        a=b.index(bytes.fromhex('fffeff02')+'D1'.encode('utf-16-le'),p,end)-2
        at,depth=read_parameter(b,a,'D1')
        assert depth>0

        local=[struct.unpack_from('<2d',b,r[3]+2) for r in P]
        conn=defaultdict(list)
        for j,(x,y,_) in enumerate(src):
            assert x!=y
            conn[x].append(j)
            conn[y].append(j)
        assert all(len(v)==2 for v in conn.values())
        unused=set(range(len(src)))
        loops=[]
        while unused:
            e=min(unused)
            start=src[e][0]
            node=start
            ring=[]
            for _ in range(len(src)):
                unused.remove(e)
                a,z,c=src[e]
                dst=z if a==node else a
                assert node in (a,z)
                ring.append((node,dst,c))
                node=dst
                if node==start:
                    break
                e,=[k for k in conn[node] if k in unused]
            assert node==start
            loops.append(ring)
        assert sorted(map(len,loops))==[8,8]
        bank[i]=(local,loops,T1,depth,mark,at)
        for q in mark:
            spans.append([d,i,q,q+24,'offsetSketch.chainPlacement'])
        for q in views:
            spans.append([d,i,q,q+24,'offsetSketch.placementCacheCopy'])
        spans.append([d,i,at,at+8,'offsetSketch.checkedExtrusionDepth'])
    return d,bank,spans


def predict(w,Tshift=0,tsign=-1,dshift=0,dsign=-1):
    P,loops,T,depth,_,_=w
    low=dsign*depth+dshift
    cap=[]
    sides=[]
    for z in (0,low):
        edges=[]
        for loop in loops:
            rr=[]
            for a,b,c in loop:
                pos=lambda j,h=z: (P[j][0]+tsign*T[0]+Tshift,P[j][1]+tsign*T[1],h)
                U,V=pos(a),pos(b)
                ctr=None if c is None else pos(c)
                rr.append([U,V,30 if c is None else 31,0 if c is None else math.dist(U,ctr)])
                if z==0:
                    sides.append([U,V,pos(a,low),pos(b,low),ctr])
            edges.append(rr)
        cap.append((z,edges))
    return cap,sides


def ends(a,b,c,d):
    return min(max(math.dist(a,c),math.dist(b,d)),max(math.dist(a,d),math.dist(b,c)))


def ring_error(expect,actual):
    def err(A,B):
        a,b,k,r=A
        p,q,t,v,_,span=B
        if t!=k:return math.inf
        if t==31 and (span is None or abs(span-math.pi/2)>ANG or abs(r-v)>BAR):return math.inf
        return ends(a,b,p,q)
    if len(expect)!=len(actual):return math.inf
    return min(max(err(a,b) for a,b in zip(expect,g[i:]+g[:i]))
               for g in (actual,actual[::-1]) for i in range(len(g)))


def verify(pred,faces):
    cap,sides=pred
    if len(faces)!=18:return None
    used=set()
    e=max_radius=0.
    for z,rings in cap:
        got=[]
        for idx,t,O,N,r,loops in faces:
            if t!=50 or abs(abs(N[2])-1)>ANG or abs(O[2]-z)>BAR or len(loops)!=2:continue
            err=min(max(ring_error(x,y) for x,y in zip(rings,R))
                    for R in (loops,loops[::-1]))
            if err<=BAR:got.append((idx,err))
        if len(got)!=1:return None
        idx,err=got[0]
        used.add(idx)
        e=max(e,err)
    for a,b,c,d,ctr in sides:
        got=[]
        typ=50 if ctr is None else 51
        for idx,t,O,N,r,loops in faces:
            if t!=typ or idx in used or len(loops)!=1 or len(loops[0])!=4:continue
            if ctr is None:
                if abs(N[2])>ANG or max(abs(sum((u-v)*n for u,v,n in zip(P,O,N)))
                                           for P in (a,b,c,d))>BAR:continue
                want=[[a,b,30,0],[b,d,30,0],[d,c,30,0],[c,a,30,0]]
                rad_error=0.
            else:
                if abs(abs(N[2])-1)>ANG or math.dist(O[:2],ctr[:2])>BAR:continue
                R=math.dist(a,ctr)
                rad_error=abs(r-R)
                if rad_error>BAR:continue
                want=[[a,b,31,R],[b,d,30,0],[d,c,31,R],[c,a,30,0]]
            err=ring_error(want,loops[0])
            if err<=BAR:got.append((idx,err,rad_error))
        if len(got)!=1:return None
        idx,err,rad_error=got[0]
        used.add(idx)
        e=max(e,err)
        max_radius=max(max_radius,rad_error)
    assert len(used)==18
    return e,max_radius


def main(root,maps,native,dest):
    d,B,fields=roots(root,maps)
    A={i:(predict(w),[predict(w,Tshift=1e-6),predict(w,tsign=1),
                      predict(w,dshift=1e-6),predict(w,dsign=1)])
       for i,w in B.items()}
    dd,c,raw=json.loads(native.read_text())
    assert dd==d and c==18000
    result=[]
    T=Counter()
    for i,_,state,row in raw:
        if not row:continue
        (atom,modifier,faces),=row
        assert (atom,modifier)==(101,57)
        model,ctrl=A.pop(i)
        for v in ctrl:
            assert verify(v,faces) is None
            T['controlMisses']+=1
        found=verify(model,faces)
        assert found is not None
        T['bodies']+=1
        T['faceMatches']+=18
        T['capLoopMatches']+=4
        T['cylindricalFaces']+=8
        T['planeSideFaces']+=8
        result.append([i,state,57,B[i][3],B[i][4],B[i][5],found])
    assert not A
    T['checkedPlacementCopies']=sum(r[-1]=='offsetSketch.placementCacheCopy' for r in fields)
    dest.write_text(json.dumps(dict(id=d,counts=T,rows=result,fields=sorted(fields)),indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
