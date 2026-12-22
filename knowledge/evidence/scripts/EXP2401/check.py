from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import lzma
import struct
import sys

S,E,F=map(Path,sys.argv[1:4])
sys.path.insert(0,str(F))
sys.path.insert(0,str(E))
from box import clip,minus,plus,project,square,times,cell
from cyl3 import triple_test

def dec(z):return tuple(Q(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(z)))
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(u,v):return tuple(u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3))
def sub(a,b):return tuple(x-y for x,y in zip(a,b,strict=True))
def sg(q):return (q>0)-(q<0)
def pol(q):return 1 if q[0]>0 else -1 if q[1]<0 else 0
def interval_mul(q,h):return times(q,(h,h))
def sum_intervals(rows):
    q=(Q(0),Q(0))
    for z in rows:q=plus(q,z)
    return q

I={(q['h'],q['curve']):q for q in json.loads((E/'net.json').read_bytes())['rows'] if q['finiteCellArc']['verdict']=='simple arc through one radical join'}
base={r['h']:r for r in json.load(lzma.open(S/'EXP2271/net.json.xz')) if r['h'] in {q for q,_ in I}}
stats=Counter()
out=[]
for r in json.load(sys.stdin):
    pin=base.pop(r['h'])
    assert all(pin[k]==r[k] for k in ('h','config','code','status','digest','streamDigest'))
    for a in r['hit']:
        q=I.pop((r['h'],a['curve']),None)
        if q is None:continue
        assert a['reason']=='verified pair' and q['fin']==[z[:-1] for z in a['fins']]
        C,T=sorted(zip(a['ordered'],a['sv']),key=lambda v:v[0][1]=='CONE')
        O,A,(R,)=map(dec,C[1])
        P,D,(B,),(si,),(co,)=map(dec,T[1])
        V=cross(A,D)
        axes=D,V,A
        assert all(dot(x,x)==1 and all(z in (-1,0,1) for z in x) for x in axes)
        K,L,H=[dot(sub(O,P),u) for u in axes]
        for f,n in zip(a['fins'],a['incident'],strict=True):
            assert not n['refusal']
            for extra in n['surface']:
                if extra[1] in [C[0][0],T[0][0]] or extra[2]!='CYLINDER':continue
                stats['third-cylinder FIN uses']+=1
                if len(extra)==3:
                    stats['third-cylinder direct owner withheld']+=1
                    continue
                C0,A0,(R0,)=map(dec,extra[3:6]);ownership=extra[6]
                stats['third cylinder '+ownership]+=1
                assert R>0 and R0>0
                shape=[sg(dot(A0,u)) for u in axes]
                cut=None
                for j,u in enumerate(axes):
                    if abs(dot(A0,u))==1 and dot(A0,A0)==1:
                        cut=j
                        break
                X=project(f[-1],O,axes)
                M=tuple(dot(sub(O,C0),u) for u in axes)
                if cut is not None:
                    side=minus(sum_intervals(square(plus(X[i],(M[i],M[i]))) for i in range(3) if i!=cut),(R0*R0,R0*R0))
                    centre=dec(f[-1]);v=sub(centre,C0)
                    literal=sg(dot(v,v)-dot(v,A0)**2-R0*R0)
                    stats[f'third axis slot {cut}']+=1
                    stats['third box excludes']+=bool(pol(side))
                else:
                    side=(0,0)
                    literal=None
                    stats['noncardinal or other axes']+=1
                actual={'status':'third cylinder cell excluded'} if pol(side) else triple_test(R,B+(si/co)*K,si/co,L,H,R0,M[1],M[2],X) if cut==0 else {'status':'third support axis outside solver'}
                stats['joint '+actual['status']]+=1
                out.append(dict(h=r['h'],code=r['code'],digest=r['digest'],curve=a['curve'],edge=a['edge'],
                                vertex=f[4],extraFace=extra[0],extraSurface=extra[1],cut=cut,axisSense=shape,
                                literal=literal,thirdCellExcluded=bool(pol(side)),coaxialOrigin=bool(cut==2 and M[0]==M[1]==0),
                                axialOriginSame=M[2]==H,extraOwnership=ownership,
                                cellAxialBranchSign=pol(plus(X[2],(H,H))),triple=actual))
assert not base and not I
print(json.dumps(dict(counts=stats,rows=sorted(out,key=lambda r:(r['h'],r['curve'],r['vertex']))),
                 sort_keys=True,separators=(',',':')))
