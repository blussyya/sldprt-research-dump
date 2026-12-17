"""EXP-237. Read the first counted group of annotation views."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP234'))
from views import declare, inputs, read as standard_views, string, width

V=declare('moView_c')
A=declare('moAnnotationView_c')
MARK=declare('moPMarkRecord_c')


def group(b,a,code,n,tail):
    p=a+len(A)
    repeat=None
    out=[]
    for j in range(n):
        start=a if j==0 else p
        if j:
            tag=struct.unpack_from('<H',b,p)[0]
            assert 0x8000<=tag<0xffff and (repeat is None or repeat==tag),f'view tag {j}'
            repeat=tag
            p+=2
        name_at=p
        z,name=string(b,p)
        assert name and name.isprintable(),f'view name {j}'
        flag=b[z]
        assert flag in (0,1),f'matrix flag {j}'
        q=z+1+72*flag
        if flag:
            R=struct.unpack_from('<9d',b,z+1)
            assert all(math.isfinite(v) for v in R)
            for row in range(3):
                for col in range(3):
                    assert abs(sum(R[3*row+k]*R[3*col+k] for k in range(3))-(row==col))<=1e-12
        end=z+width(code)+72*flag
        no=struct.unpack_from('<I',b,q+85)[0]
        assert 199<=no<=4096 and struct.unpack_from('<d',b,q+24)[0]==1
        p=end+tail
        assert p<=len(b)
        out.append([start,name_at,z,q,end,p,flag,no])
    return out,p


def trailer(b,p,code,max_id,count):
    first,second=struct.unpack_from('<II',b,p)
    if second==199:
        return 'standard',p+8,first
    if code>=10000 and max_id<=first<=4096 and 200<=second<=first:
        n=struct.unpack_from('<I',b,p+8)[0]
        q=p+12+4*n
        if n<=1024 and b.startswith(MARK,q+30):
            assert all(199<=x<=first for x in struct.unpack_from(f'<{n}I',b,p+12))
            return 'custom',q,first
    if first==0 and count==1 and b.startswith(bytes.fromhex('fffeff00fffeff00'),p+4):
        return 'emptyStrings',p+12,None
    return None,p,None


def main(root,maps,dest):
    seen=set()
    total=Counter()
    by=defaultdict(Counter)
    ranges=[]
    bad=[]
    dupe=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        g=by[code]
        tail=30 if code<10000 else 32 if code<12000 else 48
        for s in f['streams']:
            if s['type'] not in ('Config-N','Definition'):
                continue
            i,b=s['id'],s['data']
            v=b.find(V)
            if v>=0 and width(code)>=90:
                rr=list(standard_views(b,v,code))
                g['modelViewNumbers']+=len(rr)
                g['modelViewNumberEqualToOrder']+=sum(struct.unpack_from('<I',b,r[3]+85)[0]==j
                                                     for j,r in enumerate(rr))
            a=b.find(A)
            if a<0:
                continue
            g['annotationGroups']+=1
            n=struct.unpack_from('<H',b,a-2)[0]
            try:
                assert 1<=n<=250
                rows,p=group(b,a,code,n,tail)
                ids=[x[-1] for x in rows]
                form,z,first=trailer(b,p,code,max(ids),n)
                assert form,'following fields'
            except (AssertionError,IndexError,ValueError,struct.error) as e:
                bad.append([d[:8],i,code,a,str(e)])
                continue
            g['groupsRead']+=1
            g['rowsRead']+=n
            g['trailer.'+form]+=1
            g['firstTrailerWordIsMaxId']+=first==max(ids)
            g['firstTrailerWordIsMaxIdPlusOne']+=first==max(ids)+1
            if len(ids)!=len(set(ids)):
                dupe.append([d[:8],i,ids])
            ranges.append([d,i,a-2,a,rows,p,z,form])
    for g in by.values():
        total.update(g)
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=total,bySaveCode=by,duplicateViewIds=dupe,
                          failures=bad,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
