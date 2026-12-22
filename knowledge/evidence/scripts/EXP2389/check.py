from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json
import lzma
import struct
import sys
from box import project,solve
from half import connected

S=Path(sys.argv[1]);mode=sys.argv[2]
proof={r['h']:r for r in json.load(lzma.open(S/'EXP2271'/f'{mode}.json.xz'))}
t=json.loads((S/'EXP2352'/f'{mode}.json').read_bytes())
t0=sum(v for k,v in t['types'].items() if 'CYLINDER/CONE' in k or 'CONE/CYLINDER' in k)//2

def vals(s):
    return tuple(Q(v[0]) for v in struct.iter_unpack('>d',bytes.fromhex(s)))
def sub(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))
def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))
def cross(u,v):
    return tuple(u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3))
def sign(x):
    return (x>0)-(x<0)
def has_unit(a): return dot(a,a)==1

count=Counter();codes=Counter();result=[]
for r in json.load(sys.stdin):
    q=proof.pop(r['h'])
    assert all(r.get(k)==q.get(k) for k in ('group','code','config','digest','streamDigest','status'))
    for v in r.get('hit',[]):
        count['chart pair']+=1
        count[v['reason']]+=1
        if 'sv' not in v:continue
        C,T=sorted(zip(v['ordered'],v['sv']),key=lambda p:p[0][1]=='CONE')
        O,A,(R,)=list(map(vals,C[1]))
        P,D,(B,),(sa,),(ca,)=list(map(vals,T[1]))
        if not has_unit(A) or not has_unit(D):
            count['nonunit axis']+=1
            continue
        if dot(A,D)!=0 or not dot(sub(P,O),cross(A,D)):
            count['not perpendicular skew']+=1
            continue
        if R<=0 or B<=0 or ca<=0 or not sa:
            count['unevaluated radius or slope']+=1
            continue
        count['perpendicular skew axes']+=1
        if v['reason']!='verified pair':continue
        count['perpendicular skew with verified FINs']+=1
        E=cross(A,D)
        codes[r['code']]+=1
        def compare(text):
            X=vals(text);d=sub(X,O);e=sub(X,P)
            u=dot(e,D);rad=B+sa/ca*u
            cyl=dot(d,d)-dot(d,A)**2-R*R
            con=dot(e,e)-u*u-rad*rad
            return [sign(cyl),sign(con) if rad>0 else None,sign(dot(d,E)),sign(dot(e,A))]
        fs=[f[6] for f in v['fins']]
        frows=[compare(f) for f in fs]
        count['literal exact FINs']+=sum(z[:2]==[0,0] for z in frows)
        count['both literal exact FINs']+=all(z[:2]==[0,0] for z in frows)
        count['opposite FIN branch signs']+=frows[0][3]*frows[1][3]==-1
        count['same FIN transverse half']+=frows[0][2]==frows[1][2]!=0
        K,L,H=[dot(sub(O,P),j) for j in (D,E,A)]
        assert all(all(u in (-1,0,1) for u in j) and has_unit(j) for j in (D,E,A))

        voxels=[project(x,O,(D,E,A)) for x in fs]
        evidence=[solve(x,R,B,sa/ca,K,L,H) for x in voxels]
        finite=connected(R,B,sa/ca,K,L,voxels,evidence)
        count['finite '+finite['verdict']]+=1
        if finite['verdict'].startswith('simple arc'):
            count['finite no whole-half radius guard needed']+=not finite['wholeHalfPositiveConeRadius']
        count.update('FIN cell '+e['state'] for e in evidence)
        count['both FIN cells positive']+=all(e['state']=='strict witness' for e in evidence)
        if r['h'].startswith('d9f52d81') and v['curve']==8:
            assert [e['state'] for e in evidence]==['strict witness','strict exclusion']

        result.append(dict(h=r['h'],code=r['code'],config=r['config'],digest=r['digest'],
                 curve=v['curve'],edge=v['edge'],chart=v['chart'],chartCount=v['chartCount'],
                 surf=v['ordered'],fin=[a[:-1] for a in v['fins']],literal=frows, finCells=evidence, finiteCellArc=finite,
                 distinctL=[bool(p and p!=q) for p,q in zip(v['limits'],v['terminals'],strict=True)],
                 chartEnds=[compare(v) for v in v['terminals']],
                 lEnds=[compare(v) if v else None for v in v['limits']]))
assert not proof and count['chart pair']==t0
print(json.dumps(dict(mode=mode,counts=count,saveCodes=codes,rows=sorted(result,key=lambda a:(a['h'],a['curve']))),
                 sort_keys=True,separators=(',',':')))
