"""EXP-544. Read nested animation objects and check saved camera transforms."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,340,542)]
from arrays import inputs,u16,u32
from expanded_face_arrays import expansion
from animation_archive import read,string,WIDE,E

CLASS=re.compile(rb'\xff\xff\x01\x00([\x04-\x60])\x00')
ATTR=struct.pack('<4Ii',0,1,0,0,-1)
SOLVERS={'moAnimAssemblySolver_c','moAnimCosmosSolver_c'}


def declaration(b,p):
    m=CLASS.match(b,p)
    if not m:
        return
    q=m.end()+m[1][0]
    name=b[m.end():q]
    if re.fullmatch(rb'[A-Za-z][A-Za-z0-9_]+',name):
        return q,name.decode()


def duplicate_end(b,start,name):
    hits=[]
    for m in re.finditer(re.escape(WIDE),b[start:]):
        p=m.start()+start
        if p<2 or u16(b,p-2)!=1:
            continue
        try:
            q,txt=string(b,p)
        except E:
            continue
        if q==len(b) and txt==name:
            hits.append(p-2)
    return hits[0] if len(hits)==1 else None


def solver_list(b,start):
    if b[start+24:start+38]!=struct.pack('<iI',-1,6)+bytes(6):
        return
    n=u32(b,start+38)
    if not 1<=n<=32:
        return
    p=start+42
    out=[]
    for _ in range(n):
        v=declaration(b,p)
        if not v or v[1] not in SOLVERS:
            return
        q,cl=v
        first,u,second,third,end=struct.unpack_from('<dIddi',b,q)
        if not (math.isfinite(first) and first>0 and second==8.0 and third==0.0 and end==-1):
            return
        out.append([p,q,q+32,cl,u])
        p=q+32
    return [start+38,p,out]


def check_rotation(M):
    if not all(math.isfinite(v) for v in M):
        return None
    a,b,c=M[:3],M[3:6],M[6:]
    det=a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
    rows=(a,b,c)
    dev=max(abs(sum(x*y for x,y in zip(u,v))-(j==k))
            for j,u in enumerate(rows) for k,v in enumerate(rows))
    return dev,abs(det-1)


def matrix(b,p):
    return struct.unpack_from('<9d',b,p+20)


def attributes(b,start,end):
    a=start+38
    d0=declaration(b,a)
    if not d0 or not d0[1].startswith('moAnim') or not d0[1].endswith('Attribute_c'):
        return
    n=u32(b,a-4)
    if not 1<=n<=500:
        return
    classes={}
    for m in CLASS.finditer(b,a,end):
        v=declaration(b,m.start())
        if v and v[1].startswith('moAnim') and v[1].endswith('Attribute_c'):
            classes[v[0]]=(m.start(),v[1])
    found=[]
    for m in re.finditer(re.escape(ATTR),b[a:end]):
        p=a+m.start()
        d=classes.get(p)
        if d:
            found.append([d[0],p,d[1],None])
        else:
            t=u16(b,p-2)
            if 0x8000<=t<0xffff:
                found.append([p-2,p,None,t])
    if len(found)<n or found[0][0]!=a:
        return
    primary,tail=found[:n],found[n:]
    view=next((r for r in primary if r[2]=='moAnimViewpointAttribute_c'),None)
    if not view:
        return
    if tail:
        if primary[-1]!=view or len({r[3] for r in tail})!=1:
            return
        times=[struct.unpack_from('<dI',b,r[0]-12) for r in tail]
        span=struct.unpack_from('<d',b,start+8)[0]
        if not (all(flag==1 for _,flag in times)
                and all(0<t<=span and math.isfinite(t) for t,_ in times)
                and all(x[0]<y[0] for x,y in zip(times,times[1:]))
                and times[-1][0]==span):
            return
    return [a-4,primary,view,tail]


def relation(a,b):
    return [sum(a[k*3+i]*b[k*3+j] for k in range(3)) for i in range(3) for j in range(3)]


def rotation_trajectory(b, start, view, tail, g):
    rows=[view,*tail]
    M=[matrix(b,r[1]) for r in rows]
    T=[struct.unpack_from('<3d',b,r[1]+100) for r in rows]
    checks=[]
    for r,m in zip(rows,M):
        p=r[1]
        err=check_rotation(m)
        shift=check_rotation(struct.unpack_from('<9d',b,p+22))
        g['matrixCandidates']+=1
        g['rotationAt1e9']+=bool(err and max(err)<=1e-9)
        g['shiftedRotationAt1e9']+=bool(shift and max(shift)<=1e-9)
        checks.append([p+20,p+92,err,shift])
    if not tail:
        return checks,None
    span=struct.unpack_from('<d',b,start+8)[0]
    times=[struct.unpack_from('<d',b,r[0]-12)[0] for r in tail]
    g['timedViewpointKeys']+=len(times)
    g['evenlySpacedKeysAt1e12']+=sum(abs(t-span*(k+1)/len(times))<=1e-12 for k,t in enumerate(times))
    g['cycleClosesExactRotation']+=M[0]==M[-1]
    turns=0.
    yaw_deviation=0.
    for p,q in zip(M,M[1:]):
        delta=relation(p,q)
        turns+=math.atan2(delta[2],delta[0])/math.tau
        yaw_deviation=max(yaw_deviation,abs(delta[4]-1),*(abs(delta[k]) for k in (1,3,5,7)))

    def displacement(m,transposed):
        r=relation(M[0],m)
        x,y=(6,2) if transposed else (2,6)
        return 1-r[0],-r[x],-r[y],1-r[8]

    def error(transposed):
        a,b,c,d=displacement(M[1],transposed)
        tx,_,tz=T[1]
        det=a*d-b*c
        if abs(det)<1e-12:
            return None
        u,v=(tx*d-b*tz)/det,(a*tz-tx*c)/det
        residuals=[]
        for m,(x,y,z) in zip(M[2:],T[2:]):
            a,b,c,d=displacement(m,transposed)
            residuals.append(math.hypot(x-a*u-b*v,y,z-c*u-d*v))
        return max(residuals,default=0.)

    return checks,[len(times),span,turns,yaw_deviation,error(False),error(True)]


def report(root,maps,reader):
    counts=defaultdict(Counter)
    out=[]
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        for s in f['streams']:
            kind=s['type']
            if kind not in ('Animator','Animator__ZLB'):
                continue
            i=s['id']
            parts=[(j,expansion(s,p,reader)) for j,p in enumerate(s['parts'])] if kind.endswith('__ZLB') else [(None,s['data'])]
            g=counts[kind]
            for j,b in parts:
                try:
                    v=read(b)
                except E:
                    continue
                if not v or v[-1]:
                    continue
                g['nestedStreams']+=1
                st,start,_=v
                name=string(b,59)[1]
                end=duplicate_end(b,start,name)
                if not end:
                    continue
                g['duplicateNameInNestedStream']+=1
                sv=solver_list(b,start)
                av=attributes(b,start,end)
                assert not (sv and av)
                mat=motion=None
                if sv:
                    g['closedSolverLists']+=1
                    g['solverRows']+=len(sv[2])
                    g['shiftedSolverCountMatches']+=u32(b,start+40)==len(sv[2])
                if av:
                    g['closedAttributeLists']+=1
                    g['attributeRows']+=len(av[1])
                    g['shiftedAttributeCountMatches']+=u32(b,start+36)==len(av[1])
                    mat,motion=rotation_trajectory(b,start,av[2],av[3],g)
                out.append([d,i,j,c,kind,start,end,sv,av,mat,motion])
    out.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    return dict(counts={k:v for k,v in counts.items() if v},rows=out)


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
