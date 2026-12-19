"""Find the verified frame widths before independent sketch-driven extrusions."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,458)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from named_scalars import generic

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
VAL=struct.Struct('<13d')
F=struct.Struct('<d')
WIDTH={137:(b'\0\0',b'\0\4'),171:(b'\0\1',b'\0\0'),243:(b'\0\1',b'\0\1')}


def frame(b,p,kind):
    if p<2 or p+108>len(b) or b[p-2:p]!=b'\0\1':
        return False
    x,y=WIDTH[kind]
    if b[p+104:p+106]!=x or b[p+106:p+108]!=y:
        return False
    L=VAL.unpack_from(b,p)
    R=L[:9]
    return (all(math.isfinite(v) and abs(v)<=100 for v in L) and L[12]==1.
            and max(abs(sum(R[i*3+k]*R[j*3+k] for k in range(3))-(i==j))
                    for i in range(3) for j in range(3))<=1e-12)


def run(root,maps,original,out):
    excluded=set(json.loads(original.read_text()))
    seen=set()
    all_rows=[]
    C=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen or h in excluded or int(h[:2],16)>=32:
            continue
        seen.add(h)
        kw=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if not kw:
            continue
        try:idx={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw)if x.get('id')and x.get('Name')}
        except BAD:continue
        C['files']+=1
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            try:
                tag=features_tag(b)
                q=[(a,z,j,idx[j,n])for a,z,j,n in candidates(b,tag)if (j,n)in idx]
                ds=[(a,z,v)for a,z,v,n,_ in generic(b,tag,c)if n=='D1']
            except BAD:
                continue
            for k,(a,z,j,typ) in enumerate(q[1:],1):
                left=q[k-1]
                if (left[3],typ)!=('Sketch','Extrusion'):
                    continue
                C['typedNextExtrusions']+=1
                p=[a-w for w in WIDTH if frame(b,a-w,w) and left[1]<a-w]
                if len(p)!=1:
                    continue
                x,=p
                C['framed']+=1
                stop=q[k+1][0] if k+1<len(q) else len(b)
                d=[v for f,t,v in ds if z<=f<stop and 1e-9<abs(F.unpack_from(b,v)[0])<=100]
                if len(d)!=1:
                    continue
                C['uniqueD1']+=1
                C['shiftedFrame']+=sum(frame(b,x+t,a-x)for t in (-4,-2,2,4))
                all_rows.append(dict(file=h,stream=i,code=c,at=x,left=left[1],end=a,
                                     owner=[left[2],left[3]],next=[j,typ],D1=d[0]))
    out.write_text(json.dumps(dict(totals=C,rows=sorted(all_rows,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(C)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
