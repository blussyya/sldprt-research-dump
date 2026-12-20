"""Compare literal stored precision words with independently bounded distances."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import json
import struct
import sys

S, original, net = map(Path,sys.argv[1:])
read=lambda f:json.loads(f.read_text())
ambient={q['edge']:q for q in read(S/'EXP1628/ambient-80.json')}
root={q['edge']:q for q in read(S/'EXP1628/roots.json')['checked']}
nearest={q['edge']:q for q in read(S/'EXP1632/nearest-85.json')}
mixed=read(S/'EXP1637/proof.json')
rings={q['edge']:q for q in mixed['row'] if q['type']=='CIRCLE'}
all_records=read(original)+read(net)
counts=Counter()
rows=[]
for q in all_records:
    h,edge,fields=q['h'],q['edge'],q['fields']
    byte_order='>' if q['byteOrder']=='be' else '<'
    val=lambda s:F(struct.unpack(byte_order+'d',bytes.fromhex(s['word']))[0])
    (size,),(linear,)=fields['bodySize'],fields['bodyLinear']
    assert size['state']==linear['state']=='positive'
    body=val(linear)
    assert q['rawMembership']==1 and F(9,10**9)<body<F(11,10**9)
    loc=fields['edge']+sum(fields['vertex']+fields['face'],[])
    assert len(loc)==5 and all(s['state']=='null' for s in loc)
    counts['sameTypedNullWords']+=len(loc)
    bounds=[]
    def record(role,lo,hi,relation):
        assert 0<lo<=hi<body
        bounds.append(dict(role=role,lower=str(lo),upper=str(hi),belowBodyResLinear=True,
                           relation=relation))
    if edge in ambient:
        a,r=ambient[edge],root[edge]
        assert h==a['h']==r['h']
        for k,role,j in [('tangentLimit','limit-T',0),('nearVertex','stored EDGE vertex',a['adjacentVertexIndex'])]:
            s,=[s for s in r['samples'] if (s['role'],s['index'])==(role,j)]
            lo=max(F(t['testRadiusMetres']) for t in a[k]['tests'] if t['strictSign'])
            hi=min(F(b) for _,b in s['storedPointDistanceToRootsMetres'])
            record(k,lo,hi,'nearest on the common support near the point')
    elif edge in nearest:
        a=nearest[edge]
        assert h==a['h']
        for index,v in zip(q['rawVertices'],a['vertices'],strict=True):
            lo,hi=map(F,v['sourceNearestMetres'])
            record(f'vertex {index}',lo,hi,'nearest on the selected finite graph')
    else:
        a=rings[edge]
        assert h==mixed['file'] and set(q['rawVertices'])==set(a['vertices'])
        for i,v in zip(a['vertices'],a['offset'],strict=True):
            assert v['axial']['side']==0
            lo,hi=(F(2)**k for k in v['radial']['pow2Metres'])
            record(f'vertex {i}',lo,hi,'distance to the full literal circle')
    counts['sourceDistanceBounds']+=len(bounds)
    assert all(s['state']=='positive' for k in ('chartChordal','chartAngular')
               if isinstance(fields[k],list) for s in fields[k])
    chart=fields['chartParameter']
    if isinstance(chart,list):
        assert len(chart)==2 and all(s['state']=='null' for s in chart)
        counts['charts']+=1
    for k,ls in fields.items():
        if isinstance(ls,list):
            if ls and isinstance(ls[0],list):ls=sum(ls,[])
            counts['wordReads']+=len(ls)
            counts['equalShiftedWords']+=sum(len(s['shiftedOffsets']) for s in ls)
    rows.append(dict(h=h,edge=edge,rawEdge=q['rawEdge'],bodyResLinear=str(body),bodyResSize=str(val(size)),bounds=bounds))
assert len(rows)==9
assert counts['sourceDistanceBounds']==18 and counts['sameTypedNullWords']==45 and counts['charts']==5
print(json.dumps(dict(counts=counts,rows=rows),sort_keys=True,separators=(',',':')))
