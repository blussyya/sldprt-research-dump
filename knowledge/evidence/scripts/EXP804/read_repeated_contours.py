"""EXP-804. Read the two contour copies and compare the owning sketch and plane."""
import json,lzma,math,re,struct,sys
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,188,192,203,225,268)]
from arrays import arrays,u16,u32
from virtual import recover
from feature_nodes import candidates,features_tag,inputs,xml
from manager import string
from placements import planes
from topology_naming_rows import indexed_seconds

KEY=bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
PFX=bytes.fromhex('010000000000000005000000')
LEAD=bytes.fromhex('a18601000100')
ALT=bytes.fromhex('a08601000000')
ONE=struct.pack('<d',1)
BAR=1e-9

def parse(b,a,eos):
    assert 0x8000<=u16(b,a)<0xffff and u16(b,a+2)==3
    W=[]; p=a+4
    for i in range(3):
        h=p+2
        assert 0x8000<=u16(b,p)<0xffff and b.startswith(PFX,h)
        assert b[h+20:h+36]==KEY and not u16(b,h+36)
        Q=[];n=h+38
        for j in range(4):
            assert 0x8000<=u16(b,n)<0xffff and u16(b,n+2)==0
            assert 0x8000<=u16(b,n+4)<0xffff
            long=b[n+19:n+23]==bytes.fromhex('fffeff00') and b[n+40:n+43]==bytes.fromhex('fffeff')
            assert (0x8000<=u16(b,n+6)<0xffff) if long else u16(b,n+6)<0x7fff
            p1=n+8+64*long
            if long:
                z,empty=string(b,n+19)
                z2,conf=string(b,n+40)
                assert z==n+23 and empty=='' and z2+12==p1 and len(conf)==8
            w=22 if j==0 else 24
            assert b[p1+12:n+w+64*long]==bytes(w-20)
            id,sec,ent=struct.unpack_from('<III',b,p1)
            assert 0<id<10000 and 700_000_000<=sec<=2_000_000_000
            Q.append([n,p1,n+w+64*long,long,id,sec,ent,u16(b,n)])
            n+=w+64*long
        assert len({q[3] for q in Q})==1
        assert len({tuple(q[4:6]) for q in Q})==1
        assert len({q[-1] for q in Q})==2 and len({q[-1] for q in Q[1:]})==1
        assert b[n:n+4]==bytes(4)
        W.append([p,h,n,n+4,Q])
        p=n+4
    assert u16(b,p)==1 and 0x8000<=u16(b,p+2)<0xffff
    q=p+4
    assert u32(b,q)==1 and q+50<=eos
    vals=struct.unpack_from('<4d',b,q+4)
    assert all(math.isfinite(x) for x in vals) and vals[3]>0
    m=u16(b,q+44)
    assert m in (0,1) and u32(b,q+46+m*4)==0
    return W,p,q+4,vals,m

def triangles(b,A,origin,M,box):
    _,_,P,L,arcs,_=A
    X=[struct.unpack_from('<dd',b,r[3]+2) for r in P]
    xyz=[tuple(origin[k]+M[k*3]*u+M[k*3+1]*v for k in range(3)) for u,v in X]
    edges=[struct.unpack_from('<HH',b,r[3]) for r in L]
    tri=hits=ctrl=0
    for q in combinations(edges,3):
        ct=Counter(x for r in q for x in r)
        if len(ct)!=3 or set(ct.values())!={2}:continue
        tri+=1
        lo,hi=([fn(xyz[x][k] for x in ct) for k in range(3)] for fn in (min,max))
        center=tuple((l+h)/2 for l,h in zip(lo,hi));diag=math.dist(lo,hi)
        if abs(diag-box[3])<=BAR:
            hits+=math.dist(center,box[:3])<=BAR
            ctrl+=math.dist(center,(box[0]+1e-6,*box[1:3]))<=BAR
    return tri,hits,ctrl

def main(root,maps,dest):
    seen=set(); totals=Counter(); records=[]; fails=Counter(); fields=[]
    by_shape=defaultdict(list)
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        if d not in ('118a3cb0',) or d in seen:continue
        seen.add(d)
        kw=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
        roles={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            i,b=s['id'],s['data']
            oth=next(x for x in f['streams'] if x['type']=='Config-N-LWDATA' and x['name'].rsplit('-',1)[0]==s['name'].rsplit('-',1)[0])
            P=planes(oth,c)
            F=list(candidates(b,features_tag(b)))
            seconds=indexed_seconds(b,c,roles)
            G=list(arrays(b,c));V,_=recover(b,c,G);G=sorted(G+[x[0] for x in V],key=lambda x:x[1])
            for m in re.finditer(re.escape(LEAD),b):
                a=m.start();h=a+12
                if b[h+20:h+36]!=KEY or not b.startswith(PFX,h) or u16(b,a+8)!=3:continue
                totals['anchors']+=1
                try:
                    u=max(x for x in F if x[0]<a);v=min(x for x in F if x[0]>a)
                    owner=u[2];z=v[0]
                    assert roles.get((owner,u[3]))=='Sketch'
                    W,B,b0,E,k=parse(b,a+6,z)
                    n=B+68
                    assert b.startswith(ALT,n)
                    needle=b[a+6:a+12]+PFX
                    alts=[x.start()+n+6 for x in re.finditer(re.escape(needle),b[n+6:z])]
                    q,=alts
                    assert u16(b,q-2)==1
                    V,C,b1,E1,k1=parse(b,q,z)
                    assert b[b0:b0+32]==b[b1:b1+32]
                    assert [x[-1][0][3] for x in W]==[x[-1][0][3] for x in V]
                    names=[r for x in W+V for r in x[-1]]
                    assert len(names)==24
                    assert {r[4] for r in names}=={owner}
                    options=[]
                    alternatives=0
                    for j in range(n+6+15,q-104):
                        if b[j-1]!=1 or b[j+96:j+104]!=ONE:continue
                        pId=u32(b,j-15)
                        if pId not in P:continue
                        O,N,M,T=P[pId]
                        R=struct.unpack_from('<9d',b,j);tr=struct.unpack_from('<3d',b,j+72)
                        if R==M and tr==T:
                            options.append((j,pId,O,N,M,T))
                            alternatives+=sum(b[j+x:j+x+104]==b[j:j+104] for x in (-2,2))
                    p,pId,O,N,M,T=options[0] if len(options)==1 else (None,None,None,None,None,None)
                    planeError=abs(sum((E[k]-O[k])*N[k] for k in range(3))) if p else None
                    A=max((x for x in G if u[0]<x[0]<a),key=lambda x:x[1],default=None)
                    tri=triangles(b,A,O,M,E) if p and A else (0,0,0)
                    shape='long' if names[0][3] else 'compact'
                    totals[shape]+=1
                    totals['names']+=len(names)
                    totals['sameOwner']+=len(names)
                    totals['savedSecondMatchesOwnClock']+=sum(r[5] in seconds.get(r[4],()) for r in names)
                    totals['boxPairs']+=1
                    totals['poseFits']+=p is not None
                    totals['shiftedPoseExactFits']+=alternatives
                    totals['shiftedEdgePrefixFits']+=sum(b[h+x:h+x+12]==PFX
                                                        for e,h,_,_,_ in W+V for x in (-2,2))
                    totals['boxOnPlane']+=planeError is not None and planeError<=BAR
                    totals['sourceTriangleCandidates']+=tri[0]
                    totals['sourceTriangleMatches']+=tri[1]
                    totals['shiftedTriangleMatches']+=tri[2]
                    totals['shiftedOwnerMatches']+=sum(r[4]+1==owner for r in names)
                    rows=[r[0] for r in names]
                    records.append([d,i,a,z,owner,v[2],shape,[b0,b1],p,pId,planeError,tri,rows])
                    by_shape[owner,b[b0:b0+32]].append((i,planeError))
                    def add(p,q,k): fields.append([d,i,p,q,k])
                    for u0 in (a+6,q):
                        add(u0,u0+2,'wrappedContour.shortTag')
                        add(u0+2,u0+4,'wrappedContour.edgeCount')
                    add(a,a+4,'wrappedContour.firstSelector')
                    add(a+4,a+6,'wrappedContour.presentWord')
                    add(n,n+4,'wrappedContour.nextSelector')
                    add(n+4,n+6,'wrappedContour.nullNextTag')
                    for e,h,m0,m1,rr in W+V:
                        add(e,h,'wrappedContour.edgeShortTag')
                        add(h,h+12,'wrappedContour.edgeKind')
                        add(h+12,h+38,'wrappedContour.edgeHeaderUnknown')
                        for t,body,end,long,j,sec,ent,tag in rr:
                            add(t,t+2,'wrappedContour.nameShortTag')
                            add(t+2,t+8,'wrappedContour.namePrefixUnknown')
                            if long:
                                add(t+8,t+19,'wrappedContour.documentPrefixUnknown')
                                add(t+19,t+23,'wrappedContour.emptyString')
                                add(t+23,t+40,'wrappedContour.documentWordsUnknown')
                                add(t+40,body-12,'wrappedContour.documentConfigurationCString')
                                add(body-12,body,'wrappedContour.documentEndUnknown')
                            add(body,body+4,'wrappedContour.sketchId')
                            add(body+4,body+8,'wrappedContour.savedSecond')
                            add(body+8,body+12,'wrappedContour.trimWordUnknown')
                            add(body+12,end,'wrappedContour.nameTailUnknown')
                        add(m0,m1,'wrappedContour.edgeEndWordsUnknown')
                    for v0 in (b0,b1):
                        add(v0-8,v0-6,'wrappedContour.boxCount')
                        add(v0-6,v0-4,'wrappedContour.boxShortTag')
                        add(v0-4,v0,'wrappedContour.boxVersionUnknown')
                        add(v0,v0+24,'wrappedContour.boxCentreMetres')
                        add(v0+24,v0+32,'wrappedContour.boxDiagonalMetres')
                    if p:
                        add(p-15,p-11,'wrappedContour.planeId')
                        add(p,p+72,'wrappedContour.planeRotation')
                        add(p+72,p+96,'wrappedContour.planeTranslationMetres')
                        add(p+96,p+104,'wrappedContour.unitScale')
                except (AssertionError,IndexError,KeyError,struct.error,ValueError,UnicodeError) as exc:
                    fails[f'{type(exc).__name__}:{exc.__traceback__.tb_next.tb_lineno if exc.__traceback__.tb_next else exc.__traceback__.tb_lineno}']+=1
    assert seen=={'118a3cb0'} and not fails
    assert totals['anchors']==150 and len(records)==150
    assert totals['names']==totals['sameOwner']==3600
    assert totals['compact']==144 and totals['long']==6
    assert totals['boxPairs']==150 and totals['poseFits']==100
    assert totals['boxOnPlane']==90
    assert not totals['sourceTriangleMatches'] and not totals['savedSecondMatchesOwnClock']
    assert not any(totals[k] for k in ('shiftedOwnerMatches','shiftedPoseExactFits','shiftedEdgePrefixFits'))
    stale=[]
    for (owner,_),group in by_shape.items():
        fit=sorted(i for i,e in group if e is not None and e<=BAR)
        for i,e in group:
            if e is not None and e>BAR and fit:
                stale.append([owner,i,e,fit])
    assert len(stale)==10 and len(by_shape)==6
    totals['boxOwnersAcrossConfigurations']=len(by_shape)
    totals['offPlaneBoxCopiesWithFitsElsewhere']=len(stale)
    dest.write_bytes(lzma.compress((json.dumps(dict(totals=totals,staleBoxes=sorted(stale),
                                   records=sorted(records),fields=sorted(fields)),
                               separators=(',',':'),sort_keys=True)+'\n').encode()))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
