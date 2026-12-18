"""EXP-815. Read the stored axis, section and sweep of the paired controls."""
import json
import lzma
import math
import re
import struct
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183,192,195,199,203,210,213,225,330,458,486,790)]
from arrays import arrays,u16,u32
from chains import CHAIN,TAIL
from feature_nodes import candidates,features_tag,inputs,xml
from named_scalars import generic
from placements import planes,pose
from source_refs import body_width
from verify_template_radii import tag
from virtual import recover

PARTS={'e241ae11','4811427e','7a8913cb','c81ff69b','6c0a13ca','03b72028','f2981cb6','ebb542a6'}
R=tag('moRevolution_c')
LR=tag('moLineRef_w')
END=tag('moRevEndSpec_c')
END_FACE=tag('moEndFaceSurfIdRep_c')
T=1e-9


def unit(a,b):
    n=math.dist(a,b)
    assert n>T
    return tuple((y-x)/n for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def side_distance(q,a,d):
    P=tuple(x-y for x,y in zip(q,a))
    place=tuple(x+dot(P,d)*v for x,v in zip(a,d))
    return math.dist(place,q),place


def main(root,maps,dest):
    cases,fields=[],[]
    for f in inputs(root,maps):
        sha,c=f['sha'],f['version']
        if sha[:8] not in PARTS:
            continue
        S,=[s for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures' and R in s['data']]
        i,b=S['id'],S['data']
        P=planes(next(v for v in f['streams'] if v['name']==S['name'].rsplit('-',1)[0]+'-LWDATA'),c)
        kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
        H={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
        ft=features_tag(b)
        F=[(p,j,H[j,n]) for p,_,j,n in candidates(b,ft) if (j,n) in H]
        d=b.index(R)+len(R)
        v,=[j for p,j,_ in F if p==d]
        a,j,k=max(q for q in F if q[0]<d)
        assert k=='Sketch'
        B=list(arrays(b,c))
        V,_=recover(b,c,B)
        G,=[x for x in B+[e[0] for e in V] if a<x[0]<x[1]<d]
        wp=[]
        for m in re.finditer(b'\x02\x00\x00\x00',b[G[1]:d]):
            q=G[1]+m.start()
            try:E=pose(b,q,c)
            except (AssertionError,struct.error,IndexError):continue
            if E[1] in P and E[5:7]==P[E[1]][2:]:
                wp.append((q,E))
        (q,E),=wp
        plane=E[1]
        O,_,M,_=P[plane]

        def world(a):
            x,y=struct.unpack_from('<2d',b,a)
            return tuple(O[k]+M[3*k]*x+M[3*k+1]*y for k in range(3))

        Y=[world(p[3]+2) for p in G[2]]
        N0=b.index(CHAIN,G[1],q)+len(CHAIN)
        n=u16(b,N0)
        C=struct.unpack_from(f'<{n}I',b,N0+2)
        e=N0+2+4*n
        assert TAIL.match(b,e+10) and u16(b,e)==1 and u32(b,e+6)==6
        tag0=b.index(LR,d)+len(LR)
        t=tag0+4+body_width(c)
        assert u32(b,tag0+4)==2 and u32(b,t)==j and b[t+12:t+16]==b'\xff'*4
        key=t+16+(4 if c>=7000 else 0)
        pid=u32(b,key)
        La={u32(b,o[1]):struct.unpack_from('<HH',b,o[3]) for o in G[3]}
        Aa={u32(b,o[1]):(u16(b,o[2]),*struct.unpack_from('<HH',b,o[3])) for o in G[4]}
        assert pid in La and pid not in C and len(C)==len(set(C)) and all(k in La or k in Aa for k in C)
        X0,X1=(Y[a0] for a0 in La[pid])
        A=unit(X0,X1)
        END0=b.index(END,tag0)+len(END)
        (v1,v2,angle_at,name0,kind),=[w for w in generic(b,ft,c) if w[0]>END0 and w[-2]=='D1']
        angle=struct.unpack_from('<d',b,angle_at)[0]
        assert kind=='D' and name0=='D1' and any(abs(angle-x)<=1e-10 for x in (2*math.pi,math.pi/2))
        assert all(not .1<abs(struct.unpack_from('<d',b,angle_at+k)[0])<=2*math.pi+1e-10 for k in (-2,2,4))
        partial=angle<2*math.pi-1e-10
        assert (b.find(END_FACE,d,tag0)>=0)==partial
        if all(k in La for k in C):
            P0=[tuple(Y[z] for z in La[k]) for k in C]
            assert len(P0)==3 and all(sum(math.dist(a,b)<=T for E in P0 for b in E)==2 for E in P0 for a in E)
            marks=[]
            for u,v0 in P0:
                A0,B0=side_distance(u,X0,A),side_distance(v0,X0,A)
                if (A0[0]<=T)!=(B0[0]<=T) and abs(dot(tuple(x-y for x,y in zip(u,v0)),A))>T:
                    marks.append((u,v0,A0,B0))
            (u,w,U,W),=marks
            if U[0]>W[0]:
                u,w,U,W=w,u,W,U
            shape=dict(kind='cone',apex=u,mouth=W[1],axis=unit(u,W[1]),minor=W[0],
                       halfAngle=math.atan2(W[0],math.dist(u,W[1])))
        else:
            k,=[k for k in C if k in Aa]
            q0,p0,p1=Aa[k]
            C0,U,V=Y[q0],Y[p0],Y[p1]
            r0=math.dist(C0,U)
            assert r0>T and abs(math.dist(C0,V)-r0)<=T
            r1,X=side_distance(C0,X0,A)
            if p0==p1:
                assert r1>r0+T and len(C)==1
                shape=dict(kind='torus',axis=A,centre=X,profileCentre=C0,major=r1,minor=r0)
            else:
                assert r1<=T and abs(math.dist(U,V)-2*r0)<=T and not partial
                l,=[La[x] for x in C if x in La]
                assert min(max(math.dist(Y[l[0]],U),math.dist(Y[l[1]],V)),
                           max(math.dist(Y[l[1]],U),math.dist(Y[l[0]],V)))<=T
                shape=dict(kind='sphere',axis=A,centre=C0,minor=r0)
        proof=dict(file=sha,stream=i,save=c,sketch=j,feature=v,axisWrapper=tag0,axisOwner=t,axisKey=[key,pid],axisFollowingWord=u32(b,key+4),
                   chain=[N0,*C],plane=plane,pose=q,endSpec=END0,angle=[angle_at,angle],partial=partial,
                   shape=shape['kind'])
        cases.append([proof,shape])
        for lo,hi,name in [(t,t+4,'axisSketchId'),(key,key+4,'axisLineP'),(angle_at,angle_at+8,'angleRad'),
                           (N0,N0+2,'sectionCount'),(N0+2,e,'sectionSegmentP')]:
            fields.append([sha[:8],i,lo,hi,'revolveControl.'+name])
    assert len(cases)==len(PARTS)
    if str(dest)=='-':
        print(json.dumps(cases,separators=(',',':')))
    else:
        R0=dict(cases=[q[0] for q in cases],fields=fields)
        dest.write_bytes(lzma.compress((json.dumps(R0,sort_keys=True,separators=(',',':'))+'\n').encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
