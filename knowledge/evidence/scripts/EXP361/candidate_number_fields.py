"""EXP-361. Test raw point and vertex number fields at matching coordinates."""
import gzip
import hashlib
import itertools
import json
import math
import subprocess
import sys
import zlib
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,343)]
from arrays import inputs
from display_point_ids import candidate

HELPER=Path(__file__).with_name('native_vertex_namespaces.cjs')
STEP=tuple(itertools.product((-1,0,1),repeat=3))
LIMIT=1e-9


def cell(point):
    return tuple(math.floor(x/LIMIT) for x in point)


def main(root,maps,rows,reader):
    indexed=defaultdict(lambda:defaultdict(list))
    for d,i,code,a,q,z,n in json.loads(gzip.decompress(rows.read_bytes())):
        indexed[d][i].append((a,q,n))
    total=Counter()
    parts=[]
    for f in inputs(root,maps):
        d=f['sha']
        if d not in indexed:
            continue
        table=indexed.pop(d)
        grid=defaultdict(set)
        c=Counter()
        for s in f['streams']:
            b=s['data']
            for r in s['parts']:
                if not r.get('chunks') or r['kind'] in ('deltas','opaque','display'):
                    continue
                raw=b''.join(zlib.decompress(b[a+8:z]) for a,z,*_ in r['chunks'])
                if not raw.startswith(b'PS\0\0'):
                    continue
                assert hashlib.sha256(raw).hexdigest()==r['digest']
                v=json.loads(subprocess.check_output(['node',str(HELPER),str(reader.resolve())],input=raw))
                assert not v.get('error'),(d,s['id'],v)
                c['partitions']+=1
                for *identities,point in v['coords']:
                    grid[cell(point)].add((*identities,tuple(point)))
        for s in f['streams']:
            for a,q,n in table.pop(s['id'],[]):
                for number,x,y,z in candidate(s['data'],a,q,n):
                    p=(x,y,z)
                    c['positions']+=1
                    if p==(0,0,0):
                        c['zeroPositionsExcluded']+=1
                        continue
                    u=cell(p)
                    found=set()
                    for delta in STEP:
                        k=tuple(x+y for x,y in zip(u,delta))
                        found.update(row for row in grid.get(k,()) if math.dist(row[-1],p)<=LIMIT)
                    c['nearNativeVertex']+=bool(found)
                    c['equalNativeVertex']+=any(row[-1]==p for row in found)
                    for index,label in enumerate(('vertexIndex','vertexNodeID','pointIndex',
                                                  'pointNodeID','vertexAttributeGroupPointer',
                                                  'pointAttributeGroupPointer')):
                        c[label+'Matches']+=any(row[index]==number for row in found)
                        c[label+'Available']+=any(bool(row[index]) for row in found)
                    c['multipleNativeCandidates']+=len(found)>1
        assert not table
        parts.append([d[:8],f['version'],c])
        total.update(c)
    assert not indexed
    print(json.dumps(dict(totals=total,files=len(parts)),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
