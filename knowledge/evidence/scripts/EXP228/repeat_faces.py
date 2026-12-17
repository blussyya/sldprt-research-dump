"""EXP-228. Read repeated face-plane placements and their component tags."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (225,226)]
from face_poses import FACE, close, dot, inputs, pose
from placements import tag

FACE_COMPONENT='moCompFace_c'
ONE=struct.pack('<d',1.)


def read_tail(b,z,n):
    limit=z+n
    raw=b[z:limit]
    assert len(raw)==n
    assert raw[:6]==bytes(6) and raw[23:]==bytes(n-23)
    assert struct.unpack_from('<I',raw,19)[0] in (0,2)
    a,c,f,v=struct.unpack_from('<iiBI',raw,6)
    assert a in (-3,-1,1,3) and c in (-3,2,3) and f==0 and v in (1,5)
    first,face=tag(b,limit,len(b))
    end,component=tag(b,first,len(b))
    assert face[2]=='class' or (face[2]=='declaration' and face[3]==FACE_COMPONENT)
    assert component[2]=='class' and struct.unpack_from('<I',b,end)[0]==2
    return limit,first,end,face,component


def placements(b,code):
    anchors={m.end():m.start() for m in re.finditer(re.escape(FACE),b)}
    if not anchors:
        return {},[]
    n=31 if code>=12000 else 25 if code>=7000 else 23
    rows=[]
    start=min(anchors)
    for m in re.compile(re.escape(ONE)).finditer(b,start):
        at=m.start()-24
        for flag in (0,1):
            p=at-49-72*flag
            if p<start or at+65+n>=len(b) or b[p+48]!=flag or b[at+32] not in (0,1):
                continue
            if p not in anchors and not (0x8000<=struct.unpack_from('<H',b,p-2)[0]<0xffff):
                continue
            try:
                o,_,_,rotation,_,t,z=pose(b,p)
                limit,c,e,face,comp=read_tail(b,z,n)
            except (AssertionError,IndexError,struct.error,ValueError,OverflowError):
                continue
            if not close(t,tuple(-dot(o,rotation[j::3]) for j in range(3))):
                continue
            rows.append((anchors.get(p,p-2),p,at,z,limit,c,e,flag,face,comp))
    return anchors,rows


def main(root,maps,dest):
    seen=set()
    combined=Counter()
    by=defaultdict(Counter)
    ranges=[]
    misses=[]
    rejects=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        n=31 if code>=12000 else 25 if code>=7000 else 23
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            anchors,rows=placements(b,code)
            if not anchors:
                continue
            g=by[code]
            g['streams']+=1
            g['declarations']+=len(anchors)
            base={p:r for r in rows if (p:=r[1]) in anchors}
            for p in sorted(anchors.keys()-base.keys()):
                misses.append([d[:8],i,code,p])
            g['declarationsRead']+=len(base)
            prior_components={r[-1][3] for r in base.values()}
            repeat_tags=set()
            for a,p,x,z,limit,c,e,flag,face,comp in rows:
                current=p in anchors
                if not current and comp[3] not in prior_components:
                    g['componentTagReject']+=1
                    rejects.append([d[:8],i,code,p,comp[3],sorted(prior_components)])
                    continue
                if not current:
                    repeat_tags.add(struct.unpack_from('<H',b,a)[0])
                g['repeated']+=not current
                g['ranges']+=1
                g['tailBytes']+=n
                g['componentTagDeclared']+=face[2]=='declaration'
                for shift in (-2,2):
                    g[f'tailOffsetShift{shift:+}Compared']+=1
                    try:
                        read_tail(b,z,n+shift)
                    except (AssertionError,IndexError,struct.error,ValueError):
                        continue
                    g[f'tailOffsetShift{shift:+}Passes']+=1
                ranges.append([d,i,a,p,x,z,limit,c,e,flag,int(current),face[2]])
            g['streamSingleRepeatTag']+=len(repeat_tags)==1
            g['streamMultipleRepeatTags']+=len(repeat_tags)>1
    for g in by.values():
        combined.update(g)
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=combined,bySaveCode=by,unread=misses,unmatchedComponents=rejects,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
