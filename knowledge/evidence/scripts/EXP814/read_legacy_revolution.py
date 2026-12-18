"""EXP-814. Read the older full-turn drill profiles and their plane poses."""
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183,192,195,203,210,213,225,330,458,486,790)]
from arrays import arrays,u16
from feature_nodes import candidates, features_tag, inputs, xml
from named_scalars import generic
from placements import I, planes
from verify_template_radii import tag
from virtual import recover

T=1e-9
PART='118a3cb0'
REV=tag('moRevolution_c')
END=tag('moRevEndSpec_c')
BODY=b'\x02\0\0\0'


def same(a,b):
    return abs(a-b)<=T


def compatible(b,p,s):
    w=p+43
    ident,_,lead,form,flag=struct.unpack_from('<IIHIB',b,w)
    if ident not in s or (lead,form)!=(0,0) or flag not in (0,1):
        return None
    a=w+15
    M=struct.unpack_from('<9d',b,a) if flag else I
    z=a+72*flag
    Q=struct.unpack_from('<3d',b,z)
    if struct.unpack_from('<d',b,z+24)[0]!=1 or (M,Q)!=s[ident][2:]:
        return None
    O=tuple(-sum(M[3*k+j]*Q[j] for j in range(3)) for k in range(3))
    if math.dist(O,s[ident][0])>T:
        return None
    return [p,w,ident,flag,a,z,O,M]


def triangle(b,V):
    P=[struct.unpack_from('<2d',b,p[3]+2) for p in V[2]]
    L=[]
    for _,a,_,q,flags,_ in V[3]:
        i,j=struct.unpack_from('<HH',b,q)
        if i==j or struct.unpack_from('<I',b,flags)[0]&1:
            continue
        Q=P[i],P[j]
        L.append((struct.unpack_from('<I',b,a)[0],Q))
    C=[]
    for i,(u,v) in L:
        if not same(u[0],v[0]) or same(u[1],v[1]):
            continue
        for apex,mouth in ((u,v),(v,u)):
            for s,(P0,P1) in L:
                for a,b0 in ((P0,P1),(P1,P0)):
                    if math.dist(a,apex)>T or not same(b0[1],mouth[1]) or same(b0[0],mouth[0]):
                        continue
                    caps=[k for k,(p,q) in L if same(p[1],mouth[1]) and same(q[1],mouth[1])
                          and min(p[0],q[0])-T<=min(mouth[0],b0[0])<=max(mouth[0],b0[0])<=max(p[0],q[0])+T]
                    if caps:
                        C.append((i,s,caps,apex,mouth,b0))
    if len(C)!=1:
        return None
    return C[0]


def main(root,maps,dest):
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==PART)
    c=f['version']
    assert c==9000
    kw=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    words={(int(x.get('id')),x.get('Name')):(x.tag,x.get('Type')) for x in xml(kw) if x.get('id') and x.get('Name')}
    data={s['name']:s for s in f['streams']}
    good,failed,fields=[],Counter(),[]
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        b=s['data']
        W=features_tag(b)
        F=[(p,j,*words[j,n]) for p,_,j,n in candidates(b,W) if (j,n) in words]
        if not any(typ=='Rotation' for _,_,_,typ in F):
            continue
        try:L=planes(data[s['name'].rsplit('-',1)[0]+'-LWDATA'],c)
        except (AssertionError,KeyError,IndexError,struct.error):
            failed['LWDATA']+=1
            continue
        V=list(arrays(b,c))
        X,_=recover(b,c,V)
        A=V+[q[0] for q in X if q[0][0] not in {v[0] for v in V}]
        P=list(generic(b,W,c))
        a=b.index(END)+len(END)
        end_prefix=b[a:a+60]
        for n,(p,j,_,typ) in enumerate(F):
            if typ!='Rotation':
                continue
            failed['seen']+=1
            if not n or F[n-1][2]!='Sketch':
                failed['parentNotSketch']+=1
                continue
            h,v,*_=F[n-1]
            end=F[n+1][0] if n+1<len(F) else len(b)
            shape=[x for x in A if h<x[0]<x[1]<p]
            if len(shape)!=1:
                failed['sketchArrays']+=1
                continue
            (G,)=shape
            pose=[]
            for m in re.finditer(re.escape(BODY),b[G[1]:p]):
                t=G[1]+m.start()
                if t+58>p:
                    continue
                try:R=compatible(b,t,L)
                except (struct.error,OverflowError):continue
                if R and R[5]+32<p:
                    pose.append(R)
            if len(pose)!=1:
                failed['placement']+=1
                continue
            (q,w,plane,flag,m0,z,O,M),=pose
            th=triangle(b,G)
            if th is None:
                failed['profileNotOneTriangle']+=1
                continue
            pots=[a for a in P if p<a[0]<min(end,p+2800) and a[-2]=='D1']
            if len(pots)!=1:
                failed['angleNodeCount']+=1
                continue
            x,_,k,*_=pots[0]
            angle_at=k+4
            angle=struct.unpack_from('<d',b,angle_at)[0]
            if not math.isfinite(angle) or abs(angle-2*math.pi)>1e-10:
                failed['notFullSweep']+=1
                continue
            hits=[p+m.start() for m in re.finditer(re.escape(end_prefix),b[p:angle_at])]
            if len(hits)!=1:
                failed['endSpecPrefix']+=1
                continue
            (spec,)=hits
            if spec==a:
                end_tag=spec-len(END)
            else:
                end_tag=spec-2
                if not 0x8000<=u16(b,end_tag)<0xffff:
                    failed['endSpecShortTag']+=1
                    continue
            kind=p-len(REV) if b.startswith(REV,p-len(REV)) else p-2
            if kind==p-2 and u16(b,kind)<0x8000:
                failed['revolutionTag']+=1
                continue
            ai,si,ci,apex,mouth,rim=th

            def point(t):
                return tuple(O[d]+M[d*3]*t[0]+M[d*3+1]*t[1] for d in range(3))

            E,B,R=map(point,(apex,mouth,rim))
            D=tuple((b-a)/math.dist(E,B) for a,b in zip(E,B))
            r=math.dist(B,R)
            half=math.atan2(r,math.dist(E,B))
            good.append(dict(stream=s['id'],feature=j,sketch=v,plane=plane,placement=[q,w,m0,z],
                             rotationFlag=flag,featureTag=kind,angleOffset=angle_at,angleRad=angle,
                             namedParameter=x,endSpec=[end_tag,spec],axisP=ai,slopedP=si,baseP=ci,
                             apex=E,base=B,axis=D,radius=r,halfAngle=half))
            for a0,z0,label in [(kind,p,'featureTag'),(end_tag,spec,'endSpecTag'),
                               (spec,spec+60,'endSpecPrefixUnknown'),(w,w+4,'planeId'),(w+14,w+15,'rotationFlag'),
                               (z,z+24,'translationMetres'),(z+24,z+32,'scale'),(angle_at,angle_at+8,'fullSweepRad')]:
                fields.append([f['sha'][:8],s['id'],a0,z0,'legacyRevolve.'+label])
            if flag:
                fields.append([f['sha'][:8],s['id'],m0,z,'legacyRevolve.rotation'])
    assert good
    if str(dest)=='-':
        print(json.dumps(dict(file=f['sha'],save=c,cases=good,rejected=failed),separators=(',',':')))
    else:
        for v in good:
            for k in ('apex','base','axis'):
                v.pop(k)
        result=dict(file=f['sha'],save=c,cases=good,rejected=failed,fields=sorted(set(tuple(q) for q in fields)))
        dest.write_bytes(lzma.compress((json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode()))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
