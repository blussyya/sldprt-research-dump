"""EXP-359. Check oriented frames before older repeated display suffixes."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs


def matrix(b,a):
    if a<0 or a+72>len(b):
        return None
    s=struct.unpack_from('<9d',b,a)
    if not all(math.isfinite(x) and abs(x)<=1.000000000001 for x in s):
        return None
    err=max(abs(sum(s[3*i+k]*s[3*j+k] for k in range(3))-(i==j)) for i in range(3) for j in range(3))
    det=s[0]*(s[4]*s[8]-s[5]*s[7])-s[1]*(s[3]*s[8]-s[5]*s[6])+s[2]*(s[3]*s[7]-s[4]*s[6])
    if err>1e-12 or abs(abs(det)-1)>1e-12:
        return None
    return err,det


def main(root,maps,suffix,dest):
    work=defaultdict(list)
    for d,i,c,p,rr in json.loads(gzip.decompress(suffix.read_bytes())):
        assert c==7000
        work[d,i].append(p)
    out=[]
    count=Counter()
    by=defaultdict(Counter)
    maximum=[0,0]
    for f in inputs(root,maps):
        d=f['sha']
        for s in f['streams']:
            i,b=s['id'],s['data']
            pp=work.pop((d,i),[])
            configured=by[i]
            for p in sorted(pp):
                count['suffixes']+=1
                exact=[(p-w,w,matrix(b,p-w)) for w in (716,644)]
                exact=[(q,w,m) for q,w,m in exact if m is not None]
                if len(exact)!=1:
                    count['missingOrAmbiguousFrames']+=1
                    continue
                q,w,m=exact[0]
                err,det=m
                maximum[0]=max(maximum[0],err)
                maximum[1]=max(maximum[1],abs(abs(det)-1))
                count['orthogonalFrames']+=1
                count['positiveDeterminant']+=det>0
                count['width'+str(w)]+=1
                configured[str(w)]+=1
                count['shiftMatches']+=sum(matrix(b,q+k) is not None for k in (-2,-1,1,2))
                out.append([d,i,p,q,q+72])
    assert not work
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(totals=count,byStream={i:c for i,c in by.items() if c},
                          maxNormAndDetErrors=maximum,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
