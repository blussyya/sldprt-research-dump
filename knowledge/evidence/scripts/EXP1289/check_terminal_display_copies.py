"""Compare the old display suffixes with same-file settings and typed footer bounds."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

BASE=Path(__file__).resolve().parent.parent
if not (BASE/'EXP183').is_dir():
    BASE=Path('research/knowledge/evidence/scripts').resolve()
sys.path[:0]=[str(BASE/f'EXP{n}') for n in(1286,1282,340,183)]
from arrays import inputs
from check_expanded_appearance import BAD, KINDS, expand
from check_legacy_display_followup import CONTROL, longest, short
from expanded_face_arrays import check_bounds
from prefixes import classify

WINDOWS={
    ('05187d94',18): [(396,508,('Definition',),(16,100),())],
    ('3a1007ea',6): [(1617,1693,('Config-N','DisplayLists__Zip'),(),())],
    ('6ff6c243',14): [
        (32539,32673,('Config-N','VisualStates__ZLB'),(124,),(16,)),
        (2171,2319,('DisplayLists__ZLB',),(112,124,136),()),
        (57201,57349,('DisplayLists__ZLB',),(112,124,136),()),
    ],
    ('e1f38af5',16): [(139512,139722,('Config-N','VisualStates__ZLB'),(124,170,186,198),(16,))],
}

def indexes(b, value):
    i=b.find(value)
    while i>=0:
        yield i
        i=b.find(value,i+1)


def copy_sources(b,d,a,z,kinds,S,C):
    probe=b[a:z]
    if len(probe)<32 or len(set(probe))<5:
        return []
    out=[]
    for name,i,j,other in S:
        if name not in kinds:
            continue
        for p in indexes(other,probe):
            if i==d and p==a:
                continue
            if name in KINDS and (not (p+len(probe)<=a or p>=z)):
                continue
            C['shiftedExactCopy']+=sum(other[p+w:p+w+len(probe)]==probe for w in CONTROL)
            out.append((name,i,j,p))
    return sorted(set(out))


def settings(f,reader):
    for s in f['streams']:
        k=s['type']
        if k in ('Definition','Config-N'):
            yield k,s['id'],None,s['data']
        elif k in KINDS:
            for j,p in enumerate(s['parts']):
                yield k,s['id'],j,expand(s,p,reader)
        elif k=='VisualStates__ZLB':
            for j,p in enumerate(s['parts']):
                q=b''.join(zlib.decompress(s['data'][a+8:z])for a,z,*_ in p['chunks'])
                assert not p.get('digest') or hashlib.sha256(q).hexdigest()==p['digest']
                yield k,s['id'],j,q


def mapped_tail(b,p,z):
    faces=[(a,end) for a,end,kind,*_ in p.get('spans',[]) if kind=='displayGeometry']
    if not faces:
        return None
    a,end=faces[-1]
    try:
        r=check_bounds(b,end,z,classify(b,a,end))
    except (AssertionError,IndexError,ValueError,struct.error,TypeError):
        return None
    return r[3] if r else None


def main(root,maps,reader,prior,followup,out,original=False):
    report=json.loads(prior.read_text())
    body={(d,i,j):r for d,i,j,c,k,a,r in report['rows']if c==4700 and r and r[-1]}
    other={(d,i,j):r for d,i,j,c,k,p,q,r in json.loads(followup.read_text())['rows']if r}
    older=defaultdict(set)
    if original:
        for row in json.loads(gzip.decompress((BASE/'EXP390/ranges.json.gz').read_bytes())):
            h,i,j,c,a,p,kind,*_=row
            if c==4700 and kind=='earlierWord':
                older[h,i,j].add(a)
    counts=Counter()
    rows=[]
    for f in inputs(root,maps):
        h=f['sha'];c=f['version']
        if c not in (1500,3400,4700):
            continue
        targets=[s for s in f['streams']if any((h,s['id'],j) in body or (h,s['id'],j) in other or
                  (original and (h[:8],s['id'])in WINDOWS)for j,_ in enumerate(s['parts']))]
        if not targets:
            continue
        S=tuple(settings(f,reader))
        for s in targets:
            i=s['id']
            for j,p in enumerate(s['parts']):
                key=h,i,j
                b=next(v for k,y,z,v in S if (y,z)==(i,j))
                terminal=None
                matches=[]
                rec=body.get(key)
                if rec:
                    stop=rec[4]
                    at=stop-26
                    candidate=(at in older[key]) if original else mapped_tail(b,p,stop)==at
                    counts['comparableSelectedProperty']+=candidate
                    if candidate and short(b,at) is not None:
                        terminal=[stop-8,stop]
                        counts['checkedTerminalShortFooter']+=1
                        counts['terminalShiftPass']+=sum(short(b,at+w)is not None for w in CONTROL)
                if original:
                    for a,z,kinds,cstrings,modes in WINDOWS.get((h[:8],i),()):
                        copies=copy_sources(b,i,a,z,kinds,S,counts)
                        assert copies,(h[:8],i,a,z)
                        for p0 in cstrings:
                            assert b[a+p0:a+p0+4]==b'\xff\xfe\xff\x00'
                        for p0 in modes:
                            at=a+p0
                            assert struct.unpack_from('<I',b,at)[0]==1
                            u,v=struct.unpack_from('<2d',b,at+4)
                            assert u==v
                        counts['matchedCopyRows']+=1
                        matches.append([a,z,copies,cstrings,modes])
                if not original and key in other:
                    for start,z,p0 in other[key]:
                        a=p0[-1]
                        candidate=b[a:z]
                        L=[]
                        for k,u,v,source in S:
                            if k not in ('Config-N','VisualStates__ZLB'):
                                continue
                            for x in indexes(source,candidate[:40]):
                                l=longest(candidate,source[x:x+len(candidate)])
                                if l>=64:
                                    L.append((l,k,u,v,x))
                        for n in sorted({x[0]for x in L}):
                            matched=copy_sources(b,i,a,a+n,('Config-N','VisualStates__ZLB'),S,counts)
                            if matched:
                                matches.append([a,a+n,matched,[],[]])
                        counts['netInlineCopyRows']+=len(matches)
                if terminal or matches:
                    rows.append([h,i,j,c,s['type'],terminal,matches])
    out.write_text(json.dumps(dict(counts=counts,rows=sorted(rows)),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:7]),len(sys.argv)>7)
