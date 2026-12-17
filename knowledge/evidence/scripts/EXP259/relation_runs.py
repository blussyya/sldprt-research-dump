"""EXP-259. Find counted relation lists after unparsed sketch fields."""
import collections
import gzip
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/'EXP193'),str(BASE/'EXP183')]
from relations import relation,inputs,u16

FF=bytes([255])*4
MARK=re.compile(b'(?='+re.escape(FF)+b')')


def main(root,maps,dest):
    counts=collections.Counter()
    by_code=collections.defaultdict(collections.Counter)
    classes=collections.Counter()
    rows=[]
    unresolved=[]
    offset_fit=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        g=by_code[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            good={}
            for h in MARK.finditer(b):
                p=h.start()-8
                if p<2 or p+86>len(b):
                    continue
                try:
                    q,k,off,hs=relation(b,p,code,2)
                    if b[q-32:q-24]!=FF*2:
                        continue
                    good[p]=[q,k,off,hs]
                except (AssertionError, IndexError, ValueError, struct.error):
                    continue
            seen_end={v[0] for v in good.values()}
            claimed=set()
            for a in sorted(good):
                if a in seen_end:
                    continue
                trail=[]
                q=a
                while q in good and q not in claimed:
                    claimed.add(q)
                    r=good[q]
                    trail.append([q,*r])
                    q=r[0]
                n=len(trail)
                if n<2:
                    continue
                g['runsWithMultipleRecords']+=1
                if u16(b,a-2)!=n:
                    g['countMismatch']+=1
                    if n>=32:
                        unresolved.append([d[:8],i,code,a,q,n,u16(b,a-2),'count'])
                    continue
                g['countMatches']+=1
                p3=q
                done=[]
                try:
                    n3=u16(b,p3)
                    p3+=2
                    assert n3<=100
                    for _ in range(n3):
                        z,k,off,hs=relation(b,p3,code,3)
                        done.append([p3,z,k,off,hs])
                        p3=z
                    tr=b[p3:p3+10]==bytes(10) and u16(b,p3+10)>=0x8000
                except (AssertionError, IndexError, ValueError,struct.error):
                    tr=False
                if not tr:
                    g['noVerifiedFollowingList']+=1
                    unresolved.append([d[:8],i,code,a,q,n,u16(b,q),'following fields'])
                    continue
                g['verifiedPairsLists']+=1
                g['verifiedTwoEntityRelations']+=n
                g['verifiedThreeEntityRelations']+=len(done)
                g['verifiedBytes']+=p3-(a-2)
                for arity,rs in ((2,trail),(3,done)):
                    for p,z,k,off,hs in rs:
                        classes[arity,k]+=1
                        g['relationTypeOffset.'+str(off)]+=1
                runs={k:[r for r in trail if r[2]==k] for k in (16,60)}
                if runs[16] and runs[60]:
                    v,w=(collections.Counter(tuple(r[4][1][:2]) for r in runs[k]) for k in (16,60))
                    f1=collections.Counter(tuple(r[4][0][:2]) for r in runs[60])
                    offset_fit.append([d[:8],i,a,len(runs[16]),len(runs[60]),sum((v&w).values()),len(f1)])
                rows.append([d,i,code,a-2,a,q,p3,trail,done])
    for c in by_code.values():
        counts.update(c)
    data=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(counts=counts,byCode=by_code,types=[[*k,v] for k,v in sorted(classes.items())],
                          offsetFitComparisons=offset_fit,unresolved=unresolved,rangesSHA256=hashlib.sha256(data).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
