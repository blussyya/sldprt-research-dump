"""EXP-193. Read counted sketch relation lists with no preceding dimensions."""
import gzip
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183, 192)]
from arrays import arrays, inputs, u16, u32
from virtual import recover

MINUS = bytes.fromhex('ffffffff')
EPS = 1e-9  # metres


def relation(b, start, code, arity):
    assert b[start+8:start+12] == MINUS
    choices = [offset for offset in (26,28,29)
               if 1 <= u32(b,start+offset) <= 85 and u16(b,start+offset+4)==2]
    assert len(choices)==1
    off=choices[0]
    kind=u32(b,start+off)
    p=start+off+(16 if off==26 else 14)
    handles=[]
    for _ in range(arity):
        tag=u16(b,p)
        p+=2
        declared=None
        if tag==0xffff:
            schema,n=struct.unpack_from('<HH',b,p)
            assert schema==1 and 0<n<=64
            declared=b[p+4:p+4+n].decode('ascii')
            assert re.fullmatch(r'sg[A-Za-z_0-9]*Handle[A-Za-z_0-9]*',declared)
            p+=4+n
        else:
            assert tag>=0x8000
        assert b[p+2:p+6]==MINUS
        if code>=7000:
            assert u32(b,p+6)==0
        handles.append([tag, u16(b,p), declared])
        p+=10 if code>=7000 else 6
    p+={1:0,2:40,3:6}[arity]
    assert p<=len(b)
    return p,kind,off,handles


def endpoints(b, lines, xy, slot):
    if slot>=len(lines):
        return None
    r=lines[slot]
    if u32(b,r[4])&1:
        return None
    u,v=struct.unpack_from('<HH',b,r[3])
    if max(u,v)>=len(xy):
        return None
    return xy[u],xy[v]


def checks(b, pts, lines, kind, hs, g, arity):
    xy=[struct.unpack_from('<dd',b,r[3]+2) for r in pts]
    if arity==1 and kind in (4,5):
        slot=hs[0][1]
        ep=endpoints(b,lines,xy,slot)
        if ep is None:
            g['axisUnresolved']+=1
            return
        a,z=ep
        axis=1 if kind==4 else 0
        g['axisChecks']+=1
        g['axisMatches']+=abs(a[axis]-z[axis])<=EPS
        g['axisSwappedMatches']+=abs(a[1-axis]-z[1-axis])<=EPS
        ep=endpoints(b,lines,xy,slot+1)
        if ep is not None:
            a,z=ep
            g['nextSlotChecks']+=1
            g['nextSlotMatches']+=abs(a[axis]-z[axis])<=EPS
    if arity==3 and kind==11:
        ids=[h[1] for h in hs]
        for j,slot in enumerate(ids):
            ep=endpoints(b,lines,xy,slot)
            indices=[v for i,v in enumerate(ids) if i!=j]
            if ep is None or max(indices)>=len(pts):
                continue
            (xa,ya),(xz,yz)=ep
            dx,dy=xz-xa,yz-ya
            length=math.hypot(dx,dy)
            if length<=EPS:
                continue
            signed=lambda q: ((q[1]-ya)*dx-(q[0]-xa)*dy)/length
            along=lambda q: (q[0]*dx+q[1]*dy)/length
            p,q=(xy[i] for i in indices)
            g[f'symChecks{j}']+=1
            g[f'symMatches{j}']+=(abs(signed(p)+signed(q))<=EPS and abs(along(p)-along(q))<=EPS)


def main(root, maps, dest, original):
    counts, geometry=defaultdict(Counter),Counter()
    record_types=Counter()
    raw, failures=[],[]
    seen=set()
    ledger={(d,i):v for d,i,v in json.loads(lzma.decompress(
        (BASE/'EXP186/ledger.json.xz').read_bytes()))} if original else {}
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        if d in seen:
            continue
        seen.add(d)
        c=counts[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            base=list(arrays(b,code))
            recovered,_=recover(b,code,base)
            rows=sorted([*base,*[r[0] for r in recovered]])
            for index,(a,z,pts,lines,_,_) in enumerate(rows):
                if b[z:z+38]!=bytes(38):
                    continue
                c['candidateArrays']+=1
                p=z+38
                stop=rows[index+1][0] if index+1<len(rows) else len(b)
                for arity in (1,2,3):
                    start=p
                    n=u16(b,p)
                    p+=2
                    if not n:
                        continue
                    rs=[]
                    try:
                        assert n<=2000
                        for j in range(n):
                            q,k,off,hs=relation(b,p,code,arity)
                            assert q<=stop
                            rs.append([p,q,k,off,hs])
                            p=q
                        if original:
                            assert any(x<=start<p<=y and label=='outside' for x,y,label in ledger[d,i])
                    except (AssertionError, struct.error, UnicodeError, IndexError):
                        failures.append([d,i,code,a,start,arity,n,len(rs),p])
                        break
                    c[f'group{arity}']+=1
                    c[f'records{arity}']+=len(rs)
                    c['bytes']+=p-start
                    for _,_,k,off,hs in rs:
                        c['typeOffset'+str(off)]+=1
                        record_types[arity,k]+=1
                        checks(b,pts,lines,k,hs,geometry,arity)
                    raw.append([d,i,a,start,p,arity,rs])
    data=json.dumps(raw,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(byCode=counts,geometry=geometry,failures=failures,
                          recordTypes=[[a,k,n] for (a,k),n in sorted(record_types.items())],
                          rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    root,maps,dest=map(Path,sys.argv[1:4])
    main(root,maps,dest,sys.argv[4]=='original')
