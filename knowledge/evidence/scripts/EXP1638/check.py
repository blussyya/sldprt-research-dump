"""Compare exact seam enclosures to each separate literal native precision word."""
from collections import Counter
from fractions import Fraction as F
import json
import struct
import sys

base={(x['h'],x['rawEdge'],x['face']):x for x in json.load(open(sys.argv[1])) if x['status']=='strict unchanged FIN carrier mismatch'}
def decode(w):
    assert w['state']=='positive'
    endian='<' if w['byteOrder']=='le' else '>'
    return F(struct.unpack(endian+'d',bytes.fromhex(w['word']))[0])
rows=json.load(sys.stdin)
assert len(rows)==17
for r in rows:
    h=r['h'];sp,pl=r['rawFacesInSpunPlaneOrder']
    p=base.pop((h,r['rawEdge'],sp))
    assert pl==p['otherFace'] and r['seamProofFace']==p['face']
    a,b=p['strictSpinSeamMetresTimes1e50']
    assert type(a) is type(b) is int and 0<a<=b
    top=F(b,10**50)
    vals={'edge':decode(r['edgeTolerance']),
          'spunFace':decode(r['faceToleranceInSpunPlaneOrder'][0]),
          'planeFace':decode(r['faceToleranceInSpunPlaneOrder'][1]),
          'bodyResolution':decode(r['bodyResLinear'])}
    assert all(top<x for x in vals.values())
    assert r['vertexTolerance']==[{'state':'no record'}]*2
    assert all(x['toleranceToOriginal']['state']=='null sentinel' for x in r['finOrder'])
    r['seamBoundsMetresTimes1e50']=[a,b]
    r['upperOverWord']={k:str(top/x) for k,x in vals.items()}
    r['strictLimitComparisonUsesTolerancePolicy']=False
assert not base
groups={role:[] for role in ['edge','spunFace','planeFace','spunFINCarrier','planeFINCarrier','bodyLinear','bodySize']}
for r in rows:
    words=[r['edgeTolerance'],*r['faceToleranceInSpunPlaneOrder'],*(x['toleranceToOriginal']for x in r['finOrder']),
           r['bodyResLinear'],r['bodyResSize']]
    for role,w in zip(groups,words):
       groups[role].append(w)
shiftTests={k:{'ordinalReads':len(v)*4,'exactByteMatches':sum(len(w['shiftMatches']) for w in v),
               'distinctSpans':len({(w['section'],w['offset'])for w in v})}for k,v in groups.items()}

summary={'shiftTests':shiftTests,'rawEdgeWords':dict(Counter(r['edgeTolerance']['word']for r in rows)),
         'spunFaceWords':dict(Counter(r['faceToleranceInSpunPlaneOrder'][0]['word']for r in rows)),
         'planeFaceWords':dict(Counter(r['faceToleranceInSpunPlaneOrder'][1]['word']for r in rows)),
         'bodyLinearWords':dict(Counter(r['bodyResLinear']['word']for r in rows)),
         'distinctRawBodies':len({r['rawBody']for r in rows}),
         'maximumSeamUpperOverWord':{k:str(max(F(r['upperOverWord'][k])for r in rows))for k in rows[0]['upperOverWord']},
         'positiveFinIsSpunCount':sum(r['positiveFinIsSpun']for r in rows)}
print(json.dumps({'rows':rows,'summary':summary},sort_keys=True,separators=(',',':')))
