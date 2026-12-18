from collections import Counter
import json
from pathlib import Path
from struct import unpack_from
import re
import sys

P = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs

want = {d: g for d,_,g in json.loads(Path(sys.argv[3]).read_text())['rows']
        if d in ('03764871','ef1d5cfe','a4ecc6f5')}
expected = {'03764871': bytes.fromhex('2c802a8002000004'),
            'ef1d5cfe': bytes.fromhex('2c802a8002000000'),
            'a4ecc6f5': bytes.fromhex('ae802d8002000000')}
K = bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
counts=Counter()
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d=f['sha'][:8]
    if d not in want:
        continue
    stream,=[s for s in f['streams'] if s['type']=='Config-N-ResolvedFeatures']
    G=want.pop(d)
    b=stream['data']
    t=expected[d]
    guids=sorted(q[1] for _,_,_,table in G for q in table)
    for source,N,C,rows in G:
        if d=='a4ecc6f5' and N==946:
            continue
        assert N==C==len(rows)
        assert all(q[2]==14 for q in rows) and len(set(q[3] for q in rows))==N
        first=rows[0][0]
        prefix=[]
        for m in re.finditer(re.escape(t),b[max(12,first-1024):first]):
            p=max(12,first-1024)+m.start()
            if b[p-12:p-4]==b'\x00'*8 and unpack_from('<I',b,p-4)[0]==N:
                prefix.append(p)
        prefix=[p for p in prefix if not any(p<x<first for x in guids)]
        a,=prefix
        assert a<=first and b[rows[-1][1]:rows[-1][1]+16]==b'\x00'*16
        p=a
        details=[]
        ords=[]
        for begin,end,kind,pointer,node,ordinal in rows:
            assert b[p:p+8]==t and b[begin:begin+4]==bytes.fromhex('fffeff24')
            assert end-begin==76 and p<begin<end
            markers=[p+m.start() for m in re.finditer(re.escape(K),b[p:begin])]
            counts['rowsWithOneReferenceSignature']+=len(markers)==1
            topo=[(x-4,unpack_from('<I',b,x-4)[0]) for x in markers]
            counts['rowsWithZeroTopologyWord']+=len(topo)==1 and topo[0][1]==0
            details.append([p,begin,end,pointer,node,ordinal,topo])
            ords.append(ordinal)
            p=end
        counts['countRegisterShift'] += any(b[a-4+k:a+k]==b[a-4:a] for k in (-2,2))
        order='descending-rank' if ords==list(range(N-1,-1,-1)) else ('ascending-attribute' if ords==sorted(ords) else 'other')
        counts[order]+=1
        counts['rows']+=N
        counts['size']+=p-a
        out.append([d,stream['id'],f['version'],source,a,p,N,order,details])
assert not want
print(json.dumps(dict(counts=counts,rows=sorted(out)),indent=2,sort_keys=True))
