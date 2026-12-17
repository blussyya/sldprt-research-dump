"""EXP-198. Compare appearance records in the configuration and display archives."""
import gzip
import hashlib
import json
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
for n in (170,191):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from manager import string
from names import inputs


def declaration(name):
    return struct.pack('<HHH',65535,1,len(name))+name.encode('ascii')


V=declaration('moVisualProperties_c')
U=declaration('moUnitsTable_c')
END=declaration('visStateVisualStateAttribute_c')
PLANE=declaration('moTransRefPlaneData_c')


def stream(s):
    b=s['data']
    if not s['type'].endswith('__ZLB'):
        return b
    return b''.join(zlib.decompress(b[a+8:z]) for p in s['parts'] for a,z,*_ in p['chunks'])


def prefix(raw,a,end):
    p,name=string(raw,a+12)
    z,material=string(raw,p)
    assert z+32<=end
    return z


def main(root,maps,dest):
    bins=defaultdict(Counter)
    lengths=defaultdict(Counter)
    exceptions=[]
    raw=[]
    seen=set()
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        count=bins[code]
        appearance={}
        mgr=None
        views=[]
        for s in f['streams']:
            k=s['type']
            if k not in ('Config-N','CMgr','VisualStates','VisualStates__ZLB'):
                continue
            b=stream(s);i=s['id']
            if V not in b:
                count[k+'NoAppearance']+=1
                continue
            assert b.count(V)==1
            a=b.index(V);p=a+len(V)
            if k=='Config-N':
                assert b.count(U)==1
                end=b.index(U,p)
                if b.find(PLANE,p,end)>=0 or end-p>2048:
                    count['configUnverifiedEnd']+=1
                    exceptions.append([d,i,'configFollowerAfterAnotherRecord',end-p])
                    continue
                z=prefix(b,p,end)
                data=b[p:end]
                appearance.setdefault(data,[]).append(i)
                count['configRecords']+=1
                count['configBytes']+=end-a
                lengths[k][len(data)]+=1
                raw.append([d,i,'config',a,p,z,end])
            elif k=='CMgr':
                mgr=(i,a,p,b)
            else:
                end=b.find(END,p)
                if end<0:
                    count[k+'NoFollower']+=1
                    continue
                z=prefix(b,p,end)
                count['expandedView' if k.endswith('__ZLB') else 'directView']+=1
                count['viewBytes']+=end-a
                views.append((i,k,a,p,end,b))
                lengths[k][end-p]+=1
                raw.append([d,i,k,a,p,z,end])
        if appearance and mgr:
            i,a,p,b=mgr
            count['mgrCompared']+=1
            pairs=[(v,ss) for v,ss in appearance.items() if b.startswith(v,p)]
            if len(pairs)==1:
                data,ss=pairs[0]
                end=p+len(data)
                assert b[p:end]==data
                z=prefix(b,p,end)
                count['mgrUniqueMatch']+=1
                count['mgrMatchBytes']+=end-a
                count['mgrCopiedToMoreConfigs']+=len(ss)>1
                lengths['CMgr'][len(data)]+=1
                raw.append([d,i,'manager',a,p,z,end,ss])
            else:
                exceptions.append([d,i,'manager',len(pairs)])
            for shift in (-2,2):
                count['mgrShift'+str(shift)]+=any(b.startswith(v,p+shift) for v in appearance)
        for i,k,a,p,end,b in views:
            if not appearance:
                continue
            count['viewCompared']+=1
            data=b[p:end]
            count['viewFullMatch']+=data in appearance
            for shift in (-2,2):
                count['viewShift'+str(shift)]+=b[p+shift:end+shift] in appearance
            count['viewFirstColorMatch']+=any(data[:4]==v[:4] for v in appearance)
            count['viewNonzeroColorMatch']+=data[:4]!=bytes(4) and any(data[:4]==v[:4] for v in appearance)
            count['viewMaterialNamesMatch']+=any(
                data[12:prefix(b,p,end)-p]==v[12:prefix(v,0,len(v))] for v in appearance)
    totals=Counter()
    for x in bins.values():
        totals.update(x)
    body=json.dumps(raw,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(body,mtime=0))
    print(json.dumps(dict(files=len(seen),codes=bins,totals=totals,lengths=lengths,
                          exceptions=exceptions,rangesSHA256=hashlib.sha256(body).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
