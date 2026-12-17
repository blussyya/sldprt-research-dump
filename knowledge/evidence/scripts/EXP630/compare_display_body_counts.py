"""EXP-630. Compare header word counts with independently grouped display bodies."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,190,191,340)]
from arrays import inputs, u16
from expanded_face_arrays import expansion
from manager import headers
from prefixes import BODY, classify

ERR = (AssertionError,IndexError,KeyError,ValueError,UnicodeError)


def read_bodies(span,b):
    geometry=[(a,z) for a,z,kind,*_ in span['spans'] if kind=='displayGeometry']
    if not geometry:
        return
    try:
        rec=[classify(b,a,z) for a,z in geometry]
    except ERR:
        return
    p=rec[0][1]-2-len(BODY)
    if p<2 or not b.startswith(BODY,p):
        return
    n=u16(b,p-2)
    if not 0<n<=len(rec):
        return
    k=u16(b,p+len(BODY))
    for _ in range(n-1):
        if not 0<k<len(rec):
            return
        a=rec[k][1]
        if not 0x8000<=u16(b,a-4)<65535:
            return
        width=u16(b,a-2)
        if not width:
            return
        k+=width
    if k==len(rec):
        return n


def main(root,maps,reader,ranges,summary):
    wanted=defaultdict(list)
    payload=lzma.decompress(ranges.read_bytes())
    assert hashlib.sha256(payload).hexdigest()==json.loads(summary.read_text())['rangesSHA256']
    for d,i,fields in json.loads(payload):
        a,z=next((a,z) for a,z,name in fields if name=='localListWords')
        assert (z-a)%4==0
        wanted[d,i].append((z-a)//4)
    selected={d for d,_ in wanted}
    counts=Counter()
    matches=defaultdict(Counter)
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        if d not in selected:
            continue
        by_type={s['type']:s for s in f['streams']}
        try:
            active,=[v[4] for v in headers(by_type['CMgrHdr2']['data'],3400 if c==3800 else c)[0] if v[3]]
        except ERR:
            continue
        observations=set()
        for s in f['streams']:
            if s['type']=='DisplayLists':
                n=read_bodies(s,s['data'])
                if n:
                    observations.add(n)
            elif s['type'] in ('DisplayLists__Zip','DisplayLists__ZLB'):
                for section in s['parts']:
                    n=read_bodies(section,expansion(s,section,reader))
                    if n:
                        observations.add(n)
        if len(observations)!=1:
            continue
        expected,=observations
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures' or f'Config-{active}-ResolvedFeatures' != s['name'].split('/')[-1]:
                continue
            vals=wanted.get((d,s['id']))
            if not vals:
                continue
            counts['activeStreamsCompared']+=1
            counts['lastHeaderCountMatchesDisplayGroups']+=vals[-1]==expected
            for n in vals:
                counts['headerCountsCompared']+=1
                counts['headerCountMatchesDisplayGroups']+=n==expected
                matches[n][expected]+=1
    print(json.dumps(dict(counts=counts,comparedHeaderCountToDisplayGroups=matches),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
