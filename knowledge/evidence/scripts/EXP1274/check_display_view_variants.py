"""Read counted view-like rows between line fonts and the copied root frame."""
from collections import Counter, defaultdict
import json
import lzma
import math
import re
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,191,211,234,237,242)]
from arrays import inputs
from annotation_views import A, group
from definition import image_transform
from display_line_fonts import MGR, choices
from manager import string
from views import VIEW, read

WIDE=b'\xff\xfe\xff'
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
M=struct.Struct('<9d')
XYZ=struct.Struct('<3d')
D=struct.Struct('<d')
U=struct.Struct('<I')
SHIFT=(-4,-2,2,4)
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)


def orthogonal(R):
    if not all(math.isfinite(x) and abs(x)<=1+1e-12 for x in R):
        return False
    return max(abs(sum(R[3*i+t]*R[3*j+t] for t in range(3))-(i==j))
               for i in range(3) for j in range(3))<=1e-12


def text(b,p,z):
    if not b.startswith(WIDE,p):
        return None
    e,s=string(b,p)
    if e<=z and s and len(s)<=256 and s.isprintable():
        return e,s
    return None


def row(b,p,z):
    a=text(b,p,z)
    if not a:
        return None
    q,n=a
    k=q+16
    value=text(b,k,z)
    if not value:
        return None
    e,v=value
    if not v.endswith(n) or len(v)-len(n)!=5 or e>=z:
        return None
    f=b[e]
    if f not in (0,1):
        return None
    t=e+1+72*f
    p3=t+67
    if p3>=z:
        return None
    R=M.unpack_from(b,e+1) if f else I
    if not orthogonal(R):
        return None
    T=XYZ.unpack_from(b,t)
    scale=D.unpack_from(b,t+24)[0]
    if not (all(math.isfinite(v) and abs(v)<=100 for v in T) and abs(scale-1)<=1e-12):
        return None
    c=text(b,p3,z)
    if not c:
        return None
    z3,third=c
    if len(third)!=46 or not third.isascii() or any(x.isspace() for x in third):
        return None
    return dict(rowAt=p,firstEnd=q,secondAt=k,secondEnd=e,rotation=bool(f),vectorAt=t,
                scaleAt=t+24,thirdAt=p3,end=z3,nonzeroVector=any(x!=0 for x in T)),n,v,third,R,T


def parse(b,c,z):
    if not (0<=c<c+4<z):
        return None
    n=U.unpack_from(b,c)[0]
    if not 1<=n<=48:
        return None
    p=c+4
    rr=[]
    for i in range(n):
        x=row(b,p,z)
        if not x:
            return None
        rr.append(x)
        p=x[0]['end']+(4 if i+1<n else 0)
    if z-p not in (4,9,17):
        return None
    return rr


def indexed(f):
    standard,annotation,ids=defaultdict(list),defaultdict(list),defaultdict(set)
    for s in f['streams']:
        if s['type'] not in ('Definition','Config-N'):
            continue
        b,c=s['data'],f['version']
        p=b.find(VIEW)
        if p>=0:
            try:
                for a,n,x,q,z,flag,R,t in read(b,p,c):
                    standard[string(b,n)[1]].append((R,t,s['type']))
            except BAD:
                pass
        p=b.find(A)
        if p>=2:
            n=struct.unpack_from('<H',b,p-2)[0]
            w=30 if c<10000 else 32 if c<12000 else 48
            if 1<=n<=250:
                try:
                    for a,i,z,q,_,e,flag,k in group(b,p,c,n,w)[0]:
                        R=M.unpack_from(b,z+1) if flag else I
                        key=string(b,i)[1]
                        annotation[key].append((R,XYZ.unpack_from(b,q),s['type']))
                        ids[key].add(k)
                except BAD:
                    pass
    return standard,annotation,ids


def scopes(f):
    c=f['version']
    D=next((x for x in f['streams'] if x['type']=='Definition'),None)
    if not D or c<8000:
        return []
    definition=D['data']
    try:
        (p,t,z),*_=image_transform(definition,c,[])
    except BAD:
        return []
    if t-p!=72:
        return []
    ref=definition[p:z]
    scopes=[]
    for s in f['streams']:
        if s['type']!='DisplayLists':
            continue
        b=s['data'];q=b.find(MGR)
        if q<0:
            continue
        for _,_,a in choices(b,q):
            z=b.find(ref,a)
            while z>=0:
                if a+46<z<=a+8192:
                    scopes.append((s['id'],a,z))
                z=b.find(ref,z+1)
    return sorted(set(scopes))


def main(root,maps,selection,out):
    S=defaultdict(list)
    if selection.name!='-':
        for h,c,i,a,z in json.loads(lzma.decompress(selection.read_bytes())):
            S[h].append((i,a,z))
    counters=defaultdict(Counter)
    all_rows=[]
    fails=[]
    seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        targeted=S.pop(h,()) if selection.name!='-' else scopes(f)
        if not targeted:
            continue
        st={s['id']:s for s in f['streams'] if s['type']=='DisplayLists'}
        G=counters[c]
        std,ann,ids=indexed(f)
        for i,a,z in targeted:
            b=st[i]['data']
            G['checked']+=1
            options=[]
            for m in re.finditer(WIDE,b[a:z]):
                pos=a+m.start()-4
                if pos>=a and (rr:=parse(b,pos,z)):
                    options.append((pos,rr))
            if len(options)!=1:
                G['unsupported']+=1
                fails.append([h,i,c,a,z,len(options)])
                continue
            cAt,rr=options[0]
            G['accepted']+=1
            G['rows']+=len(rr)
            G['bodyBytes']+=rr[-1][0]['end']-cAt
            G['beforeCount'+str(cAt-a)]+=1
            G['afterTable'+str(z-rr[-1][0]['end'])]+=1
            G['shiftCount']+=sum(bool(parse(b,cAt+d,z))for d in SHIFT)
            H=[]
            G['allThirdTextSameWithinTable']+=len({r[3] for r in rr})==1
            for w,n,n2,n3,R,T in rr:
                at=w['rowAt'];p=w['end']
                G['shiftRow']+=sum(bool(row(b,at+d,z))for d in SHIFT)
                G['setsRotationFlag']+=w['rotation']
                w['standardName']=bool(std.get(n))
                w['standardRotation']=any(math.dist(R,Q)<=1e-12 for Q,_,_ in std.get(n,()))
                w['standardExactFrame']=any(R==Q and T==v for Q,v,_ in std.get(n,()))
                w['annotationName']=bool(ann.get(n))
                w['annotationID']=U.unpack_from(b,w['firstEnd'])[0] in ids.get(n,())
                G['shiftedAnnotationID']+=sum(U.unpack_from(b,w['firstEnd']+d)[0] in ids.get(n,()) for d in SHIFT)
                w['annotationRotation']=any(math.dist(R,Q)<=1e-12 for Q,_,_ in ann.get(n,()))
                w['annotationExactFrame']=any(R==Q and T==v for Q,v,_ in ann.get(n,()))
                G['nonzeroAnnotationFrame']+=w['nonzeroVector'] and w['annotationExactFrame']
                this_vector=XYZ.pack(*T)
                w['nonzeroAnnotationBits']=w['nonzeroVector'] and any(this_vector==XYZ.pack(*v)
                    and R==Q for Q,v,_ in ann.get(n,()))
                G['nonzeroVectorShiftWitness']+=sum(b[w['vectorAt']+d:w['vectorAt']+d+24]==this_vector
                    for d in SHIFT) if w['nonzeroAnnotationBits'] else 0
                G['nonzeroVectorWithoutAnnotationID']+=w['nonzeroVector'] and not w['annotationID']
                G['matchingStoredAnnotationRotation']+=w['rotation'] and w['annotationExactFrame']
                w['someOtherViewRotation']=any(math.dist(R,Q)<=1e-12
                    for name,dct in itertools_view(std,ann) if name!=n for Q,_,_ in dct)
                for k,x in w.items():
                    if isinstance(x,bool):
                        G[k]+=x
                H.append(w)
            all_rows.append(dict(file=h,stream=i,code=c,left=a,right=z,countAt=cAt,rows=H))
    assert not S
    top=sum(counters.values(),Counter())
    for key in ('shiftCount','shiftRow','shiftedAnnotationID'):
        top.setdefault(key,0)
    out.write_text(json.dumps(dict(totals=top,byCode=counters,rows=sorted(all_rows,key=lambda r:(r['file'],r['stream'],r['left'])),
                                  rejected=sorted(fails)),sort_keys=True,separators=(',',':'))+'\n')
    print(top)


def itertools_view(*rows):
    for table in rows:
        yield from table.items()


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
