"""EXP-218. Check the fit-point copies and short tails after spline payloads."""
import gzip
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,184,187):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import arrays,inputs,u32
from later import extra
from splines import MODES,payload

# Each row gives the slot count, ordinal list offset and saved XY offset.
LAYOUT={7:(5,18,58),9:(9,18,54),4:(2,12,40)}


def main(root,maps,dest):
    counts=defaultdict(Counter)
    tail_lengths=defaultdict(Counter)
    observed=[]
    frames=[]
    ok=set()
    open_cases=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in ok:
            continue
        ok.add(sha)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for a,z,pts,_,_,_ in arrays(b,code):
                if b[z:z+30]==bytes(30):
                    continue
                try:
                    rows=extra(b,z,code)
                except (IndexError,AssertionError,struct.error):
                    continue
                if not rows or rows[0][1]!=z+12:
                    continue
                for i,(_,start,end,*_) in enumerate(rows):
                    next_start=rows[i+1][1] if i+1<len(rows) else None
                    limit=len(b) if next_start is None else next_start
                    try:
                        row=payload(b,end,limit,pts,check_repeated_knots=False)
                    except (IndexError,AssertionError,struct.error):
                        open_cases.append([sha[:8],s['id'],a,i,'curve before tail'])
                        continue
                    if row is None or row[-1] is None:
                        continue
                    _,_,ids,_,curve=row
                    tail,mode=curve[4],curve[-2]
                    n=len(ids)
                    c=counts[f'{code}/{mode}']
                    c['curves']+=1
                    if next_start is not None:
                        gap=next_start-tail
                        tail_lengths[f'{code}/{mode}'][gap]+=1
                        # These frames were extracted in EXP-169 independently of the curve list.
                        middle=[x for x in s['parts'] if tail<=x['start']<x['end']<=next_start]
                        for x in middle:
                            p,q=x['start'],x['end']
                            if x['mode']!='frame' or not x.get('schema'):
                                continue
                            c['nativeFrame']+=1
                            duplicated=u32(b,p-5)==q-p+1
                            followed=u32(b,q+4)&65535==16
                            c['frameHasLengthPlusOne']+=duplicated
                            c['frameFollowedBy16']+=followed
                            frames.append([sha,s['id'],a,i,mode,tail,p,q,next_start,
                                           duplicated,followed,x['digest']])
                    if mode in MODES:
                        continue
                    if mode not in LAYOUT or n!=LAYOUT[mode][0]:
                        open_cases.append([sha[:8],s['id'],a,i,'fit point layout'])
                        continue
                    _,first,xy=LAYOUT[mode]
                    end_xy=tail+xy+n*16
                    assert end_xy<=limit
                    slots=struct.unpack_from(f'<{n}I',b,tail+first)
                    assert slots==tuple(range(n))
                    raw=[b[pts[k][3]+2:pts[k][3]+18] for k in ids]
                    found=b[tail+xy:end_xy]
                    assert found==b''.join(raw)
                    c['fitPointCopies']+=n
                    c['ordinalEqualToSourceSlot']+=sum(k==v for k,v in zip(slots,ids))
                    c['reverseStillMatches']+=found==b''.join(reversed(raw))
                    c['reverseChecks']+=1
                    if max(ids)+1<len(pts):
                        shifted=b''.join(b[pts[k+1][3]+2:pts[k+1][3]+18] for k in ids)
                        c['nextSlotStillMatches']+=found==shifted
                        c['nextSlotChecks']+=1
                    observed.append([sha,s['id'],a,i,mode,tail,tail+first,tail+first+4*n,
                                     tail+xy,end_xy,next_start])
    obj=dict(fit=sorted(observed),frames=sorted(frames))
    raw=json.dumps(obj,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=counts,tailBytes=tail_lengths,openCases=open_cases,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
