"""Check both saved planar FIN trims without replacing either curve."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json
import lzma
import sys

scripts=Path(sys.argv[1])
s=scripts/'EXP1802/check.py'
src=s.read_text()
ns={'sys':sys}
exec(compile(src[:src.index('new=json.load')],str(s),'exec'),ns)
g=scripts/'EXP1815/gap.inc'
exec(compile(g.read_text().split('old=Path(sys.argv[3])')[0],str(g),'exec'),ns)
grab,cross,dot,between,optimality,nearest,bracket,square,sub,step=map(ns.get,(
    'grab','cross','dot','between','certify_minimum','nearest_point_to_segment',
    'bracket','d2','sub','step'))

def pword(x):
    if x is None:
        return None
    v=ns['num'](bytes.fromhex(x[1]))
    return v if v is not None and v>0 else None

def prepare(shape):
    if shape is None:
        return 'not an indexed NURBS p-curve',None
    why,info=ns['phase'](shape)
    if why:
        return why,None
    if info['degree']!=1 or shape['flags']!=[False,False] or shape['M']!=[2,2] or shape['n']!=[1,2,2,2]:
        return 'not one bounded affine p-curve span',None
    O,A,X=list(map(grab,shape['plane']))
    Y=cross(A,X)
    u,v,u2,v2=grab(shape['C'])
    points=[tuple(o+x*U+y*V for o,x,y in zip(O,X,Y)) for U,V in ((u,v),(u2,v2))]
    a,b=grab(shape['K'])
    assert a<b
    cut=[grab(p)[0] for p in shape['p']]
    assert all(a<=p<=b for p in cut) and cut[0]!=cut[1]
    own,vertex=[list(map(grab,shape[k])) for k in ('xyz','fin')]
    vector=sub(points[1],points[0])
    ends=[step(points[0],vector,(p-a)/(b-a)) for p in cut]
    assert any(sub(*ends))
    assert [P==R for P,R in zip(ends,own,strict=True)]==info['matchesTrim']
    assert [P==R for P,R in zip(ends,vertex,strict=True)]==info['matchesFIN']
    return None,(ends,own,vertex,info)

def digest(v):
    return sha256(json.dumps(v,separators=(',',':'),sort_keys=True).encode()).hexdigest()

now=json.load(sys.stdin)
old=json.load(lzma.open(sys.argv[2]))
assert len({a['h'] for a in now})==len(now)
keys={a['h'] for a in now}
assert len(keys) in (2,1000)
old=[a for a in old if a['h'] in keys]
counts=Counter()
output=[]
for new,before in zip(now,old,strict=True):
    for e in new['edges']:
        block=[p.pop() for p in e[3]]
        if not any(block):
            continue
        assert len(block)==2 and all(block)
        a,b=block
        assert a['order']==b['order'][::-1] and a['senses']==b['senses'][::-1]
        assert set(a['senses'])=={'+','-'} and a['edgePrecision']==b['edgePrecision']
        assert len(set(a['order']))==2 and a['vertexPrecision']==b['vertexPrecision'][::-1]
        counts['reciprocalPlanarPairs']+=1
        traces=[];tested=[]
        for f,wrap in zip(e[3],block,strict=True):
            why,d=prepare(wrap['shape'])
            traces.append(d)
            if d is None:
                counts['refusedOwnTrims']+=1
                tested.append({'fin':f[0],'trim':f[2],'refused':why})
                continue
            ends,own,vertex,info=d
            v2=[square(P,Z) for P,Z in zip(ends,vertex,strict=True)]
            t2=[square(P,Z) for P,Z in zip(ends,own,strict=True)]
            words=list(map(pword,wrap['vertexPrecision']))
            vp=[z<w*w if w is not None else None for z,w in zip(v2,words,strict=True)]
            states=[r==0 for r in t2]
            tested.append(dict(fin=f[0],trim=f[2],face=f[4],vertices=wrap['order'],senses=wrap['senses'],
                    spans=1,degree=1,traceWordDigest=info['literalGeometryWordsSHA256'],
                    exactSavedTrimEndpoints=states,vertexDistance24=list(map(bracket,v2)),
                    vertexBoundPass=vp,vertexPrecision=wrap['vertexPrecision']))
            counts['admittedOwnTrims']+=1
            counts['exactTrimEndpoints']+=sum(states)
            counts['verifiedVertexTolerances']+=sum(z is True for z in vp)
        edge_word=a['edgePrecision']; tol=pword(edge_word)
        result={'file':new['h'],'code':new['code'],'config':new['config'],'body':e[1],'edge':e[0],
                'twoOwnedFinTraces':tested,'edgePrecision':edge_word}
        if all(traces):
            A=traces[0][0]; B=traces[1][0][::-1]
            D=[square(r,s) for r,s in zip(A,B,strict=True)]
            wrong=[square(r,s) for r,s in zip(A,B[::-1],strict=True)]
            H=max([nearest(x,*B) for x in A]+[nearest(x,*A) for x in B])
            L=between(A,B)
            witnesses=optimality(A,B,L)
            assert 0<L<=H<=max(D)
            assert H==max([nearest(x,*A) for x in B[::-1]]+[nearest(x,*B) for x in A[::-1]])
            passed=tol is not None and max(D)<tol*tol
            wrong_pass=tol is not None and max(wrong)<tol*tol
            result.update(minimumGap24=bracket(L),symmetricHausdorff24=bracket(H),affinePairedMaximum24=bracket(max(D)),
                minimumOptimalityWitness=witnesses,identityPairWithinEdgeBound=passed,wrongOrderWithinEdgeBound=wrong_pass)
            all_vertex=all(p is True for tr in tested for p in tr['vertexBoundPass'])
            exact_own=all(p for tr in tested for p in tr['exactSavedTrimEndpoints'])
            allnative=passed and all_vertex and exact_own
            result['allCheckedNativeTolerantEdgeConditions']=allnative
            counts['admittedPairs']+=1
            counts['nativeEdgeBoundProved']+=passed
            counts['wrongOrderRejected']+=not wrong_pass
            counts['allCheckedNativeTolerantEdgeConditions']+=allnative
        output.append(result)
    assert new==before
assert len(output)==12
assert counts['admittedPairs']==4 and counts['allCheckedNativeTolerantEdgeConditions']==4
print(json.dumps(dict(distanceUnitMetres='1e-24',priorRows=len(now),priorSHA256=digest(now),rows=output,counts=counts),
                 sort_keys=True,separators=(',',':')))
