"""Check 131-byte flagged pattern rows and their link indices."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,193)]
from arrays import inputs, u16
from relations import relation

KIND=struct.pack('<IHH',57,2,1)
STRIDE=131
MINUS=bytes([255])*4


def read_list(b,code,p):
    n=u16(b,p-2)
    z=p+n*STRIDE
    if not 2<=n<=2048 or z>len(b):
        return None
    data=[]
    for j in range(n):
        r=p+j*STRIDE
        if not b.startswith(KIND,r+29):
            return None
        try:
            end,kind,offset,hs=relation(b,r,code,2)
        except (AssertionError,IndexError,ValueError,struct.error,UnicodeError):
            return None
        if end!=r+107 or offset!=29 or b[end:end+4]!=MINUS:
            return None
        l,s,i=struct.unpack_from('<3H',b,r+113)
        if i!=j or max(l,s)>=n:
            return None
        data.append([r,l,s,i,all(h[0]==hs[0][0] for h in hs)])
    return z,data


def main(root,maps):
    counts=Counter()
    by=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        counts['files']+=1
        for stream in f['streams']:
            if stream['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=stream['data'],stream['id']
            for m in re.finditer(re.escape(KIND),b):
                p=m.start()-29
                if p<2:
                    continue
                result=read_list(b,code,p)
                if result is None:
                    continue
                z,data=result
                n=len(data)
                cs=by[code]
                cs['lists']+=1
                cs['rows']+=n
                cs['bytes']+=z-p+2
                back_count=[sum(1 for _,l,s,j,_ in data if data[l][2]==j),
                            sum(1 for _,l,s,j,_ in data if data[s][1]==j),
                            sum(1 for _,l,s,j,_ in data if data[l][2]==j and data[s][1]==j)]
                cs['predecessorBack']+=back_count[0]
                cs['successorBack']+=back_count[1]
                cs['bothBack']+=back_count[2]
                cs['sameHandleTag']+=sum(r[-1] for r in data)
                cs['shiftedListCount']+=sum(u16(b,p-2+k)==n for k in (-2,2) if p+k>=2)
                rows.append([d,code,i,p-2,p,z,data,back_count])
    for c in by.values():
        counts.update(c)
    return dict(counts=counts,bySaveCode=by,ranges=sorted(rows))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
