"""Check repeated endings before four independently located display CStrings."""
from bisect import bisect_right
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}')for x in (183,195,271,336)]
from arrays import inputs
from display_handle_repeats import strings
from parameters import short as parameter, features_tag
from post_favourite_settings import IDENTITY

D=struct.Struct('<d')
ONE=D.pack(1)
TRAILER=struct.Struct('<BHHI')
START=(-4,-2,0,2,4)


def probe(root,maps,index,original):
    data=json.loads(lzma.decompress(index.read_bytes()) if index.suffix=='.xz' else index.read_text())
    T=defaultdict(list)
    if original:
        for h,code,i,k,a,z,l,r,s in data['rows']:
            if k=='Config-N-ResolvedFeatures' and l=='parameter.headerTailUnknown' and r=='parameterDisplayTail.fourCStrings':
                T[h[:8],i].append((a,z))
    else:
        for h,i,code,left,right,owner,context,q,*_ in data['rows']:
            if q is None:
                continue
            T[h,i].append((None,q))
    C=Counter(); widths=defaultdict(Counter); R=[]
    for f in inputs(root,maps):
        h=f['sha'][:8];code=f['version']
        for s in f['streams']:
            if not (rows:=T.pop((h,s['id']),None)):
                continue
            b=s['data']
            try:
                hits=sorted({p for _,_,p,_ in parameter(b,features_tag(b),code)})
            except (AssertionError,struct.error):
                C['unreadableNamedTag']+=len(set(rows))
                continue
            for a,z in sorted(set(rows),key=lambda x:x[1]):
                C['displayTails']+=1
                k=bisect_right(hits,z-8)-1
                if k<0:
                    continue
                if a is None:
                    a=hits[k]
                elif a!=hits[k]:
                    C['configuredAnchorNotNearest']+=1
                    continue
                n=z-a
                if not 80<=n<=500:
                    continue
                C['usableAnchor']+=1
                E=strings(b,z)
                if not E:
                    continue
                end=E[-1]
                lengths=[m for m in (282,310)if b[end+m+80:end+m+152]==IDENTITY]
                if len(lengths)!=1:
                    continue
                C['tailWitness']+=1
                g=widths[code,n,lengths[0]]
                g['rows']+=1
                exact=b[z-17:z-9]
                flag,zero,first,second=TRAILER.unpack_from(b,z-9)
                tail=first if flag==zero==0 and first==second else None
                candidates=[j for j in START if b[z-17+j:z-9+j]==ONE]
                yes=candidates==[0] and tail is not None
                C['unitAtMinus17']+=exact==ONE
                C['closedTrailer']+=yes
                C['unitElsewhere']+=bool(set(candidates)-{0})
                g['closedTrailer']+=yes
                g['selector'+str(tail)]+=1
                g['unitZero']+=exact==bytes(8)
                v=D.unpack_from(b,a)[0]
                large=1e-8<=abs(v)<=1000 and v not in (-1,1) and math.isfinite(v)
                flags=[]
                if large:
                    C['nontrivialFirstScalar']+=1
                    for d in (31,39,47,55,63,71,72,180,236):
                        if a+d+8<=z and b[a+d:a+d+8]==b[a:a+8]:
                            flags.append(d)
                    C['scalarCopyAt63']+=63 in flags
                    if 63 in flags:
                        C['unshiftedScalarCopyAt63']+=all(b[a+63+d:a+71+d]!=b[a:a+8]for d in START if d)
                        C['unshiftedScalarSource']+=all(b[a+d:a+d+8]!=b[a:a+8]for d in START if d)
                r=b[end+40:end+48]
                g['at40IsParameter']+=large and r==b[a:a+8]
                g['at40IsZero']+=r==bytes(8)
                g['at274IsParameter']+=large and b[end+274:end+282]==b[a:a+8]
                R.append([h,s['id'],code,a,z,n,lengths[0],tail,yes,candidates,flags,
                          E[-1]-z,[E[j]-E[j-1]-4 for j in range(1,5)]])
    assert not T
    return dict(counts=C,forms=[[*k,v]for k,v in sorted(widths.items())],rows=sorted(R))


if __name__=='__main__':
    args=sys.argv[1:]
    O='--original' in args
    print(json.dumps(probe(*map(Path,[x for x in args if x!='--original']),O),indent=1,sort_keys=True))
