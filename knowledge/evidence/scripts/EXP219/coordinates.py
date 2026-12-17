"""EXP-219. Compare external reference coordinates with receiving sketch entities."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (170,183,184,188,192,199):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import arrays,inputs,u16,u32
from names import candidates,features_tag
from references import archive,tag
from source_refs import indexed_sketches,object_ranges,NUMBER,ENTITY,body_width
from virtual import recover

EPS=1e-12  # metres
LABELS={0:'point',1:'line',2:'arc'}
# The gap is from the saved version word to the final CString prefix.
LAYOUT={50:(0,(30,)),54:(0,(30,)),
        86:(1,(64,38)),90:(1,(64,38)),110:(1,(64,38)),114:(1,(64,38)),135:(1,(64,38)),
        124:(2,(102,76,38)),128:(2,(102,76,38)),147:(2,(102,76,38)),151:(2,(102,76,38))}


def geometry(b,rs,kind,j):
    row=rs[kind][j]
    if kind==0:
        assert row[0]=='p'
        slots=[j]
    else:
        slots=list(struct.unpack_from('<HH',b,row[3]))
        if kind==2:
            slots.append(u16(b,row[2]))
    return [b[rs[0][i][3]+2:rs[0][i][3]+18] for i in slots]


def near(p,q):
    return math.dist(struct.unpack('<dd',p),struct.unpack('<dd',q))<=EPS


def source(b,name,q,n,code,sketches,expected):
    m=NUMBER.fullmatch(name)
    if not m or ENTITY.get(m[1])!=LABELS[expected]:
        return None
    a=q+body_width(code)
    owner=u32(b,a)
    choices=sketches.get((owner,m[3]),[])
    if len(choices)!=1:
        return None
    rs,=choices
    try:
        p,t=tag(b,a+8,n)
        assert t[2] in ('class','wideClass','declaration') and u32(b,p+2)==0xffffffff
        j=u16(b,p)
        assert u32(b,rs[expected][j][1]+(6 if expected==0 else 4))==int(m[2])
        return geometry(b,rs,expected,j)
    except (AssertionError,IndexError,struct.error,UnicodeError):
        return None


def main(root,maps,dest):
    seen=set()
    total=defaultdict(Counter)
    by_code=defaultdict(Counter)
    rejected=[]
    raw=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            base=list(arrays(b,code))
            refs=list(object_ranges(b,base,code))
            if not refs:
                continue
            more,_=recover(b,code,base)
            original=sorted([*base,*(r for r,_,_ in more)],key=lambda r:r[0])
            _,sketches=indexed_sketches(b,original,list(candidates(b,features_tag(b))))
            owner={}
            for arr in original:
                for kind,segments in enumerate(arr[2:5]):
                    for j,p in enumerate(segments):
                        if kind==0 and p[0]!='p':
                            continue
                        owner[p[1]+(45 if kind==0 else 43)]=(arr[2:5],kind,j)
            for p,z,_,q,n,name in refs:
                if p not in owner:
                    continue
                _,_,_,_,stamp=archive(b,p,z)
                if stamp is None:
                    continue
                shift=n-stamp[2]
                rs,kind,j=owner[p]
                layout=LAYOUT.get(shift)
                if not layout or layout[0]!=kind:
                    continue
                offsets=layout[1]
                a=[n-o for o in offsets]
                ref=geometry(b,rs,kind,j)
                xyz=[struct.unpack_from('<ddd',b,x) for x in a]
                xy=[b[x:x+16] for x in a]
                g=total[LABELS[kind]]
                by_code[code][LABELS[kind]]+=1
                g['objects']+=1
                g['pairs']+=len(ref)
                g['pairsBitEqual']+=sum(x==y for x,y in zip(xy,ref))
                g['thirdCoordinateZero']+=sum(z0==0 for _,_,z0 in xyz)
                tests=[near(x,y) for x,y in zip(xy,ref)]
                g['objectsMatchingReceiver']+=all(tests)
                g['nonzeroObjects']+=any(math.hypot(*struct.unpack('<dd',x))>EPS for x in ref)
                g['shiftedXYStillMatches']+=all(near(b[x+2:x+18],y) for x,y in zip(a,ref))
                if kind:
                    g['reversedXYStillMatches']+=all(near(x,y) for x,y in zip(xy,ref[1::-1]+ref[2:]))
                if not all(tests) or not all(z0==0 for _,_,z0 in xyz):
                    rejected.append([sha[:8],s['id'],p,shift,kind])
                    continue
                lo=a[0]
                gap_fields=[]
                if kind:
                    t=u16(b,lo+24)
                    assert 0x8000<=t<0xffff
                    gap_fields.append([lo+24,lo+26,'embeddedClassTag'])
                    if kind==2:
                        n2=a[1]+24
                        assert b[n2:n2+12]==bytes.fromhex('000000000000000001000000')
                        assert u16(b,n2+12)==t
                        gap_fields.extend([[n2,n2+12,'arcWordsUnknown'],
                                           [n2+12,n2+14,'embeddedClassTag']])
                assert n-a[-1] in (30,38)
                assert b[a[-1]+24:n]==bytes(n-a[-1]-24)
                gap_fields.append([a[-1]+24,n,'zeroWordsUnknown'])
                st=source(b,name,q,n,code,sketches,kind)
                if st is not None:
                    g['sourceReferencesCompared']+=1
                    src_direct=all(near(x,y) for x,y in zip(xy,st))
                    sr=st[1::-1]+st[2:] if kind else st
                    src_either=src_direct or all(near(x,y) for x,y in zip(xy,sr))
                    g['matchesSourceAsStored']+=src_direct
                    g['matchesSourceEitherOrder']+=src_either
                    g['receiverButNotSource']+=not src_either
                widths={'point':['pointXYZ'],'line':['startXYZ','endXYZ'],
                        'arc':['startXYZ','endXYZ','centreXYZ']}[LABELS[kind]]
                fields=sorted([*gap_fields,*[[p0,p0+24,k] for p0,k in zip(a,widths)]])
                assert fields[0][0]==lo and fields[-1][1]==n and all(x[1]==y[0] for x,y in zip(fields,fields[1:]))
                raw.append([sha,s['id'],p,n,kind,shift,fields])
    data=json.dumps(sorted(raw),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=total,bySaveCode=by_code,rejected=rejected,
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
