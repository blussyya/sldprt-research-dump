from collections import Counter
from pathlib import Path
import json
import lzma
import struct
import sys

S=Path(sys.argv[1])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
old=json.load(lzma.open(S/'EXP2160/proof.json.xz'))
pick=['geometricCircleGeometricSupport','rawCircleGeometricSupport','rawCircleRawSupport']
rows={}
focus=set(old['sameStrictUseRingOnlyBodies'])
for q in old['results']:
 for f in q['results']:
    if all(f[k]=='strictWholeLocusMismatch' for k in pick):
        key=(q['source'],q['edge'],f['fin'],f['face'])
        assert key not in rows
        rows[key]=q,f
assert len(rows)==643 and len(focus)==83
F0=Counter();C=Counter();distinct=set();stamps=set();proof=[];target=set()
bins=[]
def floor2(q):
    assert q>0
    n=q.numerator.bit_length()-q.denominator.bit_length()
    while F(2)**n>q:n-=1
    while F(2)**(n+1)<=q:n+=1
    return n
for z in json.load(sys.stdin):
    body=z['bodyPrecision']
    assert body['state']=='positive' and body['bits']=='3e45798ee2308c3a'
    b=F(struct.unpack('>d',bytes.fromhex(body['bits']))[0])
    F0['bodies']+=1;stamps.add(body['bits'])
    for r in z['rims']:
        assert r['status']=='joined'
        edge=r['edgePrecision'];F0['edge_'+edge['state']]+=1
        for f in r['uses']:
            face=f['precision'];F0['faceUse_'+face['state']]+=1
            distinct.add((z['h'],f['face'],face['at'],face['state']))
            key=(z['h'],r['edge'],f['fin'],f['face'])
            if key not in rows:continue
            q,g=rows.pop(key);S0=f['surface']
            assert z['expanded']==q['frame'] and z['stream']==q['stream'] and S0['type']==g['kind'] and S0['id']==g['surface']
            C['strictUses']+=1
            C['bothLocalNull']+=edge['state']==face['state']=='null'
            if z['h'] in focus:target.add(z['h'])
            E=r['source'];M,N,X=[v(E,k)for k in ('centre','normal','x_axis')]
            R,=v(E,'radius');role=S0['type']
            d2=None
            if role=='PLANE':
                P,K=v(S0,'pvec'),v(S0,'normal');assert sq(K)>0
                # In this stratum even the raw reference directions lie in the plane.
                if not any(cross(N,K)) and not dot(X,K) and not dot(cross(N,X),K):
                    d2=dot(sub(M,P),K)**2/sq(K)
            elif role=='CYLINDER':
                P,K=v(S0,'pvec'),v(S0,'axis'); assert sq(K)>0
                # This is a distance on the centre/normal/radius circle model only.
                if not any(cross(K,N)) and not any(cross(sub(M,P),K)):
                    d2=(R-v(S0,'radius')[0])**2
            if d2 is not None:
                assert d2>0
                pe=floor2(d2);m=(pe//2)
                assert F(2)**(2*m)<=d2<F(2)**(2*(m+1))
                how='below' if d2<b*b else 'above' if d2>b*b else 'equal'
                C[role+'_constantDistance']+=1
                C[role+'_constantDistance_'+how+'BodyNumericWord']+=1
                bins.append((role,m))
                constant=dict(model='geometricPlaneAndRawCircle' if role=='PLANE' else 'geometricCircleAndCylinder',
                              distanceBinMetres=m,relativeToBodyNumericWord=how)
            else:constant=None
            proof.append(dict(key=key,code=z['code'],config=z['config'],frame=z['expanded'],surface=S0['id'],
                              edgeToleranceNullAt=edge['at'],faceToleranceNullAt=face['at'],
                              bodyResolutionAt=body['at'],constantDistance=constant))
assert not rows and len(proof)==643 and C['bothLocalNull']==643 and target==focus and len(stamps)==1
F0['distinctFaceSlots']=len(distinct)
ranges={k:[min(i for r,i in bins if r==k),max(i for r,i in bins if r==k)]for k in {k for k,_ in bins}}
print(json.dumps(dict(precisionSlots=F0,selectedRefusals=C,distanceBinsMetres=ranges,results=proof),
                 sort_keys=True,separators=(',',':')))
