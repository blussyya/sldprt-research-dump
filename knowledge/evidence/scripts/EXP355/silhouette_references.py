"""EXP-355. Read edge and vertex silhouette wrappers to their naming prefix."""
import gzip
import hashlib
import json
import re
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (203,302,312,335)]
from component_face_spans import width
from context_chain_vertices import CHAIN_COMPONENT,declaration,initial,read_string,u16
from feature_nodes import inputs
from vertex_wrapper_spans import prefix

FORMS=[(declaration('moCompSilhEdge_c'),declaration('moSilhEdgeRef_c'),'edge'),
       (declaration('moCompSilhVertex_c'),declaration('moSilhVertexRef_c'),'vertex')]
PAT=declaration('moExtFeatPatData_c')
ITEM=declaration('moLPatternItemId_c')


def strings(b,*offsets):
    out=[]
    positions=iter(offsets)
    p=next(positions)
    for step in positions:
        z,name=read_string(b,p)
        if not name:
            raise ValueError('an expected short CString is empty')
        out.append((p,z))
        p=z+step
    return out,p


def old_pattern(b,p):
    names,q=strings(b,p+34,14,2)
    if not b.startswith(PAT,q):
        return None
    s,path=read_string(b,q+len(PAT))
    if not path or not b.startswith(ITEM,s+4):
        return None
    item=s+4
    names.extend([(q+len(PAT),s)])
    more,z=strings(b,item+len(ITEM)+44,14,8,31)
    names.extend(more)
    return z,names,[(q,q+len(PAT),'patternDeclaration'),
                    (item,item+len(ITEM),'patternItemDeclaration')]


def modern_vertex(b,p):
    names=[]
    t=u16(b,p)
    if not 0x8000<=t<65535:
        return None
    q=p
    for _ in range(2):
        if u16(b,q)!=t:
            return None
        q+=2
        z,name=read_string(b,q)
        if not name:
            return None
        names.append((q,z))
        q=z
    q+=7
    for _ in range(4):
        z,name=read_string(b,q)
        if name:
            return None
        names.append((q,z))
        q=z
    more,z=strings(b,q+11,10,91)
    names.extend(more)
    return z,names,[]


def main(root,maps,dest):
    rows=[]
    counts=defaultdict(Counter)
    bodies=set()
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        for s in f['streams']:
            if s['type'] not in ('Config-N','Config-N-ResolvedFeatures'):
                continue
            b=s['data']
            for outer,inner,kind in FORMS:
                for m in re.finditer(re.escape(outer),b):
                    a,p=m.span()
                    c=counts[code]
                    c[kind+'Wrappers']+=1
                    info=None
                    if b.startswith(CHAIN_COMPONENT,p):
                        header=initial(b,p,code)
                        if header is None or header[2:]!=(1,1):
                            continue
                        x=header[1]
                        try:
                            if kind=='edge' and code==3400:
                                q,names,type_spans=old_pattern(b,x) or (None,None,None)
                            elif kind=='vertex' and code==13000:
                                q,names,type_spans=modern_vertex(b,x) or (None,None,None)
                            else:
                                q=None
                        except (AssertionError,UnicodeError,ValueError,IndexError):
                            continue
                        if q is None:
                            continue
                        info=[x,names,type_spans]
                        layout='context'
                    else:
                        if p+4>len(b) or not 0x8000<=u16(b,p)<65535 or b[p+2:p+4]!=b'\x02\0':
                            continue
                        q=p+width(code)+3
                        if q>len(b) or b[q-1]!=0:
                            continue
                        layout='ordinary'
                    r=q+len(inner)
                    if not b.startswith(inner,q) or not prefix(b,r):
                        c[kind+'RejectedInner']+=1
                        continue
                    c[kind+'Read']+=1
                    c[layout]+=1
                    c['shiftedInnerMatches']+=sum(b.startswith(inner,q+k) for k in (-2,2))
                    bodies.add(b[r:r+38])
                    rows.append([d,s['id'],code,a,p,q,r,r+38,kind,layout,info])
    raw=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for c in counts.values():
        total.update(c)
    print(json.dumps(dict(totals=total,byCode=counts,distinctPrefixes=len(bodies),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
