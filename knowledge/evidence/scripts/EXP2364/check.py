from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from math import inf,nextafter
from pathlib import Path
import json,lzma,struct,sys

S=Path(sys.argv[1])
mode=sys.argv[2]
def decode(s):
    x=bytes.fromhex(s)
    return tuple(x[0] for x in struct.iter_unpack('>d',x))

def signed_cells(word):
    x=bytes.fromhex(word)
    vals=decode(word)
    return [(Q(0),Q(1,2**1075)) if f==0 and not x[i*8]&128 else
            (Q(-1,2**1075),Q(0)) if f==0 else
            ((Q(nextafter(f,-inf))+Q(f))/2,(Q(nextafter(f,inf))+Q(f))/2)
            for i,f in enumerate(vals)]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))

def sg(x):
    return (x>0)-(x<0)

def exp(q):
    if not q:return None
    assert q>0
    k=q.numerator.bit_length()-q.denominator.bit_length()
    k-=Q(2)**k>q
    return k

def span_values(fields):
    return [tuple(map(Q,decode(s[2]))) for s in fields]

rows=json.load(sys.stdin)
assert len(rows)==1
r=rows[0]
if mode=='optional':
    frames=json.load(lzma.open(S/'EXP1688/proof.json.xz'))['frames']
    p,=[f for f in frames if all(f[k]==r[k] for k in ('h','stream','frame'))]
    assert all(p[k]==r[k] for k in ('config','code','expandedDigest','streamDigest'))
    digest=r['expandedDigest']
else:
    raw=json.load(lzma.open(S/'EXP2271/original.json.xz'))
    p,=[f for f in raw if f['h']==r['h']]
    assert all(p[k]==r[k] for k in ('config','code','digest','streamDigest'))
    digest=r['digest']
assert r['h'].startswith('db8a97e2') and len(r['results'])==6
output=[]
for a in r['results']:
    O,N=span_values(a['plane'])
    U,A,r0,s0,c0=span_values(a['cone'])
    radius,s,c=r0[0],s0[0],c0[0];box_unit=dot(A,A)==1
    assert dot(N,N)>0 and radius>0 and c!=0
    def fields(z):
        P=tuple(map(Q,decode(z)))
        w=sub(P,O)
        p=dot(w,N)
        box=signed_cells(z)
        vals=[dot(N,sub(v,O)) for v in product(*box)]
        x=dot(sub(P,U),A)
        r=radius+(s/c)*x
        q=dot(sub(P,U),sub(P,U))-x*x-r*r
        return dict(planeLiteral=sg(p),planeCellExcluded=min(vals)>0 or max(vals)<0,
                    coneUnitAxis=box_unit,positiveLiteralRadiusSign=sg(r),
                    coneLiteral=sg(q) if box_unit and r>0 else None)
    end,limit,prev,start=a['rows']
    d=sub(tuple(map(Q,decode(end))),tuple(map(Q,decode(limit))))
    bool_gap=any(b<c or d<a for (a,b),(c,d) in zip(signed_cells(end),signed_cells(limit),strict=True))
    witnesses={
        'fourXYZ':a['rows'],
        'carrierWords':[q[2] for k in ('plane','cone') for q in a[k]],
        'chartParameterWords':[q[2] for q in a['chartStored']],
    }
    sig={k:sha256(bytes.fromhex(''.join(v))).hexdigest() for k,v in witnesses.items()}
    output.append(dict(curve=a['curve'],chart=a['chart'],support=a['support'],count=a['count'],sameWordCheck=sig,
                       terminalOffset=a['terminalOffset'],limitOffset=a['limit'],
                       squaredDistanceLowerBin=exp(dot(d,d)),disjointXYZCells=bool_gap,
                       end=fields(end),limit=fields(limit),previous=fields(prev),start=fields(start),
                       chartBaseType=['zero' if x[0]==0 else 'nonzero' for x in span_values(a['chartStored'])]))
print(json.dumps(dict(mode=mode,h=r['h'],digest=digest,streamDigest=r['streamDigest'],rows=output),sort_keys=True,separators=(',',':')))
