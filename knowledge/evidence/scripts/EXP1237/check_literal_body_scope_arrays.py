"""Scan literal per-body chooser records without relying on annotated gaps."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,567)]
from arrays import inputs
from feature_nodes import xml
from standalone_topology_prefixes import prefix

HEAD=bytes.fromhex('0100000001000100')
TAGS=(b'moPerBodyChooserData_c',b'moPerBodyChooserDataWithFileName_c')


def check(b,t,z):
    def u(p):return struct.unpack_from('<I',b,p)[0]
    if t<28 or b[t:t+8]!=HEAD or b[t-8:t]!=b'\0'*8:
        return ()
    if z+40>len(b) or not prefix(b,z+2):
        return ()
    out=[]
    for p in range(t-20,max(0,t-16-4*256)-1,-4):
        n=(t-16-p)//4
        if u(p)!=n:
            continue
        v=struct.unpack_from(f'<{n}I',b,p+4)
        if not all(100<k<256 for k in v) or len(set(v))!=n:
            continue
        e=p+4+4*n
        shifts=[d for d in (-4,-2,2,4) if (q:=u(p+d)) and p+d+4+4*q==e]
        out.append((p,e,v,u(e),shifts))
    return out


def main(root,maps,out):
    original=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    counts=Counter(); by=defaultdict(Counter);rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in original:
            continue
        group={s['type']:s for s in f['streams']}
        ids={int(x.get('id')) for x in xml(group.get('KeyWords') or group.get('KeyWords__ZLB')) if x.get('id')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for tag in TAGS:
                lit=struct.pack('<3H',65535,1,len(tag))+tag
                a=-1
                while (a:=b.find(lit,a+1))>=0:
                    t=a-8; z=a+len(lit)+2
                    for q in (counts,by[c]):
                        q['literalChooser']+=1
                        q['bodyCountTwo']+=b[z-2:z]==b'\x02\0'
                    if b[z-2:z]!=b'\x02\0':
                        continue
                    found=check(b,t,z)
                    for q in (counts,by[c]):
                        q['matched']+=len(found)==1
                        q['ambiguous']+=len(found)>1
                    if len(found)!=1:
                        continue
                    p,e,vs,owner,shifts=found[0]
                    for q in (counts,by[c]):
                        q['indexedOwner']+=owner in ids
                        q['memberCount']+=len(vs)
                        q['with101']+=101 in vs
                        q['shiftedCount']+=bool(shifts)
                    rows.append(dict(file=h,code=c,stream=s['id'],countAt=p,last=e,chooser=t,end=z,
                                     literal=tag.decode(),count=len(vs),owner=owner,memberValues=vs))
    out.write_text(json.dumps(dict(counts=counts,byCode=by,rows=rows),separators=(',',':'))+'\n')
    print(counts)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
