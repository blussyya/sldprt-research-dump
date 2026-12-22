from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import itertools
import json
import lzma
import struct
import sys

S=Path(sys.argv[1]); v={x['h']:x for x in json.load(sys.stdin)}
P=(S/'EXP2190/proof.json').read_bytes()
assert sha256(P).hexdigest()=='e94c8b16f5da28830c91fd88c86283fb48d117fefedcc9c486c9a1a79f94d06a'
p=json.loads(P)['pairs']
old={x['h']:x for x in json.load(lzma.open(S/'EXP2412/proof.json.xz'))}
assert len(v)==24
allCoords={}
for h,a in v.items():
    b=old[h]
    assert all(a[k]==b[k] for k in ('group','code','cfg','stream','expandedDigest'))
    c=[tuple(Q.from_float(struct.unpack('>d',bytes.fromhex(x))[0]) for x in z) for _,_,z in a['points']]
    allCoords[h]=c

def distances(x):
    return Counter(sum((v-w)**2 for v,w in zip(a,b)) for a,b in itertools.combinations(x,2))

def metric_hash(x):
    serial=[[d.numerator,d.denominator,n] for d,n in sorted(x.items())]
    return sha256(json.dumps(serial,separators=(',',':')).encode()).hexdigest()

out=[]
for r in p:
    ha,hb=(r[k]['h'] for k in ('a','b'))
    assert all(v[h]['length']==r['length'] and v[h]['cfg']==r[k]['config'] for h,k in ((ha,'a'),(hb,'b')))
    A,B=allCoords[ha],allCoords[hb]
    row={'certifiedSource':ha,'candidate':hb,'sourceCounts':[v[ha]['count'],v[hb]['count']],
         'states':[v[ha]['status'],v[hb]['status']]}
    if not A or not B:
        row['status']='no verified nonempty matching scope'
    elif len(A)!=len(B):
        row['status']='different counted VERTEX rosters'
    else:
        a,b=map(distances,[A,B])
        assert distances([(z+Q(7,8),y-Q(3,16),-x-Q(5,4)) for x,y,z in B])==b
        if len(B)>1:
            m=max(x for x,_,_ in B)-min(x for x,_,_ in B)+1
            k=list(B); x,y,z=k[0]; k[0]=(x+2*m+1,y,z)
            # A fixed outlier must exceed the pre-shift maximum axial coordinate gap.
            assert distances(k)!=b
        row.update({'status':'same squared-distance multiset' if a==b else 'rigid distance multiset differs',
                    'pairsPerRoster':len(A)*(len(A)-1)//2,'invariantDigests':[metric_hash(a),metric_hash(b)],
                    'nonmatchingDistanceCopies':[sum((a-b).values()),sum((b-a).values())]})
    out.append(row)
strict=json.load(lzma.open(S/'EXP2160/proof.json.xz'))
withheld={r['candidate'] for r in out if r['status']=='no verified nonempty matching scope'}
assert len(withheld)==1
h,=withheld
joined=[]
for r in strict['results']:
    if r['source']!=h: continue
    assert r['frame']==v[h]['expandedDigest']
    for u in r['results']:
        keys=('geometricCircleGeometricSupport','rawCircleGeometricSupport','rawCircleRawSupport')
        if all(u[k]=='strictWholeLocusMismatch' for k in keys):
            joined.append([r['edge'],u['fin'],u['face'],u['kind']])
assert joined==[[10,46,39,'TORUS'],[42,49,39,'TORUS']]
print(json.dumps({'checkedPairs':len(out),'files':len(v),'resultCounts':Counter(r['status'] for r in out),
                  'sourceStates':Counter(a['status'] for a in v.values()),'priorVertexlessSourceRefusals':joined,'pairs':out},
                  sort_keys=True,separators=(',',':')))
