"""Read fixed-plane objects between configuration feature nodes without assigning an owner."""
from collections import Counter
from pathlib import Path
import json
import math
import struct
import sys

from check_config_light_children import BAD,SHIFT,inputs,named_nodes,xml
TAG=bytes.fromhex("ffff01001300")+b"moFixedRefPlnData_c"

ONE=struct.pack('<d',1.)
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def frame(b,p,z):
    if p<0 or p+73>z or b[p+48] not in (0,1):
        return
    o=struct.unpack_from('<3d',b,p)
    n=struct.unpack_from('<3d',b,p+24)
    f=b[p+48]
    q=p+49+72*f
    if q+24>z:
        return
    R=struct.unpack_from('<9d',b,p+49) if f else I
    T=struct.unpack_from('<3d',b,q)
    if not all(map(math.isfinite,(*o,*n,*R,*T))):
        return
    C=[R[d::3] for d in range(3)]
    if any(abs(dot(C[i],C[j])-(i==j))>1e-12 for i in range(3) for j in range(3)):
        return
    x,y,z1=C
    rhs=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0])
    if math.dist(rhs,z1)>1e-12 or math.dist(n,z1)>1e-12:
        return
    if math.dist(T,[-dot(v,o) for v in C])>1e-12:
        return
    return q+24,f,o,n,R,T


def main(root,maps,out):
    from placements import planes
    counts=Counter()
    rows=[]
    seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        Q={s['name'].lower():s for s in f['streams']}
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        K={(int(e.get('id')),e.get('Name')) for e in xml(kw) if e.get('id') and e.get('Name')} if kw else set()
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            a=b.find(TAG)
            if a<0:
                continue
            scopes=sorted(named_nodes(b,K))
            lw=Q.get(s['name'].lower()+'-lwdata')
            try:
                L=list(planes(lw,c).values()) if lw is not None else []
            except BAD:
                L=[]
            while a>=0:
                p=a+len(TAG)
                prev=max((x for x in scopes if x<a),default=None)
                stop=min((x for x in scopes if x>p),default=None)
                if prev is None or stop is None:
                    a=b.find(TAG,p)
                    continue
                counts['boundedLiteral']+=1
                k=frame(b,p,stop)
                if not k:
                    a=b.find(TAG,p)
                    continue
                end,flag,o,n,R,T=k
                tail=end+(68 if c<=6000 else 70 if c<=11000 else 76)
                bits=b[p+48:end]
                if tail+len(bits)+8>stop or b[tail:tail+len(bits)+8]!=bits+ONE:
                    counts['withoutCopiedFrame']+=1
                    a=b.find(TAG,p)
                    continue
                counts['posesWithCopy']+=1
                counts['comparedWithLW']+=bool(L)
                matches=sum(all(math.dist(x,y)<=1e-12 for x,y in zip((o,n,R,T),scope)) for scope in L)
                counts['matchesLW']+=matches
                for d in SHIFT:
                    counts[f'poseShift:{d:+d}']+=bool(frame(b,p+d,stop))
                    counts[f'copyShift:{d:+d}']+=b[tail+d:tail+d+len(bits)+8]==bits+ONE
                F=[[a,p,'fixedPlaneDeclaration'],[p,p+24,'planeOriginMetres'],[p+24,p+48,'planeNormal'],
                   [p+48,p+49,'planeRotationFlag']]
                if flag:
                    F.append([p+49,end-24,'planeRotation3x3'])
                F.append([end-24,end,'planeTranslationMetres'])
                top=tail+len(bits)
                F.append([tail,tail+1,'copiedPlaneRotationFlag'])
                if flag:
                    F.append([tail+1,top-24,'copiedPlaneRotation3x3'])
                F.extend([[top-24,top,'copiedPlaneTranslationMetres'],[top,top+8,'copiedPlaneScale']])
                rows.append(dict(file=h,code=c,stream=s['id'],precedingName=prev,nextName=stop,
                                 at=a,atCopy=tail,lwCandidates=len(L),lwMatches=matches,fields=F))
                a=b.find(TAG,p)
    out.write_text(json.dumps(dict(counts=counts,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))


if __name__=='__main__':
    E=Path(__file__).resolve().parent.parent
    sys.path.insert(0,str(E/'EXP225'))
    sys.path.insert(0,str(E/'EXP211'))
    main(*map(Path,sys.argv[1:]))
