"""EXP-519. Check three-double annotation points against attachment copies."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203)]
from arrays import inputs
from feature_nodes import string


def declaration(name):
    value=name.encode('ascii')
    return struct.pack('<HHH',65535,1,len(value))+value


POINTS={'absolute':declaration('moAbsolutePoint_c'),'attachment':declaration('moAttachPointData_c')}
TEXT=declaration('moGenericText_c')
WIDE=b'\xff\xfe\xff'


def report(root,maps):
    counts=defaultdict(Counter)
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        g=counts[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            kinds={name:[m.span() for m in re.compile(re.escape(tag)).finditer(b)]
                   for name,tag in POINTS.items()}
            texts=[m.span() for m in re.compile(re.escape(TEXT)).finditer(b)]
            for name,items in kinds.items():
                other=kinds['attachment' if name=='absolute' else 'absolute']
                for a,p in items:
                    g[name+'Declarations']+=1
                    if p+52>len(b):
                        continue
                    x=struct.unpack_from('<3d',b,p)
                    if not all(math.isfinite(v) and abs(v)<100000 for v in x):
                        continue
                    g[name+'FiniteNonzeroTriplet']+=any(x)
                    raw=b[p:p+24]
                    same=b[p+24:p+48]==raw
                    zero=b[p+24:p+48]==bytes(24)
                    g[name+'RepeatedTriplet']+=same
                    g[name+'ZeroFollowingTriplet']+=zero
                    g[name+'ShiftedCopy']+=sum(b[p+24+dx:p+48+dx]==raw for dx in (-4,4))
                    nearby=[(q,z) for q,z in other if abs(q-a)<60000]
                    hits=[q for q,z in nearby if b[z:z+24]==raw]
                    g[name+'OtherClassNearby']+=bool(nearby)
                    g[name+'OtherClassSameTriplet']+=bool(hits)
                    if name=='absolute':
                        next_text=next(((q,z) for q,z in texts if p<q and q-p==117),None)
                        if next_text and b.startswith(WIDE,next_text[1]):
                            q,z=next_text
                            try:
                                end,_=string(b,z)
                                val=struct.unpack_from('<3d',b,end)
                            except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):
                                val=None
                            if val:
                                g['followingCaptionCompared']+=1
                                g['followingCaptionSameCoordinates']+=math.dist(x,val)<=1e-9
                    result.append([d,i,code,name,a,p,same,zero,hits])
    return dict(totals=sum(counts.values(),Counter()),
                byCode={c:v for c,v in counts.items() if v},points=sorted(result))


if __name__=='__main__':
    print(json.dumps(report(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
