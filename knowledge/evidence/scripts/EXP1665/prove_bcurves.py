"""Check archived B-curve domains and exact endpoint incidence."""
from fractions import Fraction as F
from hashlib import sha256
from math import comb
from pathlib import Path
import json
import struct
import sys

S=Path(sys.argv[1])
from_basis=(S/'EXP1552/check.py').read_text().split('P=json.load(sys.stdin)')[0]
exec(compile(from_basis,'EXP1552/check.py','exec'))
from_roots=(S/'EXP1561/check.py').read_text().split('def endpoints_unique')[1].split('# Rational sample polynomials')[0]
exec(compile('def endpoints_unique'+from_roots,'EXP1561/check.py','exec'))


def val(v):
    return F(struct.unpack('<d',bytes.fromhex(v))[0])


def pack(q):
    return [q.numerator,q.denominator]


def top(r):
    if not r['shell'] or not r['body'] or not r['region']:
        return False
    si,s=r['shell'];bi,b=r['body'];ri,g=r['region']
    i,=r['r']['curves']
    k=i[0]
    e=r['edge']
    if r['bodies']!=1 or r['edges']!=1 or r['shells']!=1 or r['regions']!=1 or r['finCount']!=2:
        return False
    if not (s['body']==g['body']==bi and b['shell']==g['shell']==si and s['region']==b['region']==ri
            and g['type']=='V' and b['body_type']==2 and s['edge']==k and e['owner']==si):
        return False
    if any(s[n] for n in ('face','front_face','next')) or any(g[n] for n in ('previous','next')) or e['previous'] or e['next']:
        return False
    f,q=r['finUses']
    i,a,vi,v,pi,p,po=f
    j,b,vj,w,pj,u,pu=q
    if e['fin']!=i or a['sense']!='+' or b['sense']!='-' or a['other']!=j or b['other']!=i or a['edge']!=k or b['edge']!=k:
        return False
    if any(f[x] for f in (a,b) for x in ('loop','forward','backward','curve','next_at_vx')):
        return False
    if not vi or not vj:
        return vi is None and vj is None and r['vertices']==0
    if not (r['vertices']==2 and vi!=vj and pi!=pj and po==vi and pu==vj and v['owner']==w['owner']==bi
            and v['fin']==i and w['fin']==j and v['point']==pi and w['point']==pj):
        return False
    return a['vertex']==vi and b['vertex']==vj


def unsigned_gap(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def closed_count(counts):
    if any(x is None for x in counts):
        return None
    return sum(r[2] for r in counts)+sum(r[0] for r in counts)+int(bool(counts[-1][1]))


def endpoint_end(q,last,right):
    h=q[-1] if last else q[0]
    vec=[(len(q)-1)*(b-a)/(right) for a,b in zip(q[-2],q[-1])] if last else [
        (len(q)-1)*(b-a)/(right) for a,b in zip(q[0],q[1])]
    return [(v*h[3]-p*vec[3])/(h[3]*h[3]) for p,v in zip(h[:3],vec[:3])]


def check(r):
    prior=r['r']; f=r['spline']; p=f['degree']; n=f['n_vertices']; dim=f['vertex_dim']
    raw=r['controls']
    q=dict(h=prior['h'],code=prior['c'],stream=prior['i'],cfg=r['config'],section=[prior['a'],prior['end']],inner=prior['inner'],rf=prior['rf'],
           curveWordsSHA256=sha256(bytes.fromhex(''.join(raw))).hexdigest(),topology=top(r),
           periodic=f['periodic'],closed=f['closed'],degree=p,rational=f['rational'],unresolved=prior['unresolved'])
    u=[val(t) for t in r['knots']]; m=r['mult']
    assert len(u)==f['n_knots']==len(m) and u==sorted(set(u))
    if not (1<=p<=8 and n>p and dim==(4 if f['rational'] else 3) and len(raw)==n*dim):
        return {**q,'verdict':'unhandled basis'}
    K=[k for k,j in zip(u,m) for _ in range(j)]
    assert len(K)==n+p+1 and all(1<=k<=p+1 for k in m)
    C=[[val(x) for x in raw[i:i+dim]]+([F(1)] if dim==3 else []) for i in range(0,len(raw),dim)]
    if any(w[3]<=0 for w in C):
        return {**q,'verdict':'nonpositive raw weight'}
    ss=[(K[j],K[j+1],bezier(K[j],K[j+1],j,p,K,C)) for j in range(p,n) if K[j]<K[j+1]]
    assert ss and all(w[3]>0 for _,_,v in ss for w in v)
    ps=[v for _,_,v in ss]
    a,z=project(ps[0][0]),project(ps[-1][-1])
    q.update(spanCount=len(ps),domain=[pack(ss[0][0]),pack(ss[-1][1])],
             continuousAtInteriorKnots=all(project(u[-1])==project(v[0]) for u,v in zip(ps,ps[1:])))
    if f['periodic']:
        assert f['closed'] and all(v[2] is None for v in r['finUses'])
        d0=endpoint_end(ps[0],False,ss[0][1]-ss[0][0]);d1=endpoint_end(ps[-1],True,ss[-1][1]-ss[-1][0])
        cvec=cross(d0,d1)
        tangent_norm=dot(d0,d0)*dot(d1,d1)
        assert tangent_norm>0
        sine2=dot(cvec,cvec)/tangent_norm
        assert F(2)**-88<=sine2<F(2)**-86
        return {**q,'positionSeamSquaredMetres':pack(unsigned_gap(a,z)),'sameTangentDerivative':d0==d1,
                'sameTangentDirection':not any(cvec) and dot(d0,d1)>0,
                'tangentTurnAcute':dot(d0,d1)>0,'seamTangentSineSquared':pack(sine2),'seamTangentSinePow2':[-44,-43],
                'verdict':'periodic case kept separate'}
    if f['closed'] or not all(v[5] for v in r['finUses']):
        return {**q,'verdict':'no open two-vertex cut'}
    assert m[0]==m[-1]==p+1
    pos,neg=([val(x) for x in v[5]] for v in r['finUses'])
    if r['carrier']['sense']=='-':
        pos,neg=neg,pos
    match=[neg==a,pos==z]
    chord=sub(z,a)
    dn=[]
    if any(chord):
        for H in ps:
            w=[v[3] for v in H]
            nn=[dot(chord,sub(v[:3],sc(a,v[3]))) for v in H]
            dn.append(increasing(sub(product(difference(nn),w),product(nn,difference(w)))))
    projection=bool(dn) and None not in dn and q['continuousAtInteriorKnots']
    q.update(outerEndpointEquality=match,oppositeEndpointEquality=[neg==z,pos==a],
             outerEndpointSquaredMetres=[pack(unsigned_gap(neg,a)),pack(unsigned_gap(pos,z))],
             projectionStrict=projection,projectionMaxSubdivisions=max(dn) if projection else None)
    if not (projection and all(match)):
        roots=[endpoint_zeros(ps,v) for v in (neg,pos)]
        assert all(not any(x is None for x in r0) for r0 in roots)
        q['fullBasisEndpointRootCounts']=[closed_count(r0) for r0 in roots]
        unique=(roots[0][0]==(True,False,0) and roots[1][-1]==(False,True,0)
                and all(x==(False,False,0) for x in roots[0][1:]+roots[1][:-1]))
    else:
        unique=True
    if q['topology'] and q['continuousAtInteriorKnots'] and all(match) and unique:
        if not f['rational']:
            left_words=raw[:dim]
            right_words=raw[-dim:]
            vertices=[v[5] for v in reversed(r['finUses'])]
            if r['carrier']['sense']=='-':
                vertices.reverse()
            q['outerEndpointWordEquality']=[left_words==vertices[0],right_words==vertices[1]]
        q['verdict']='complete finite embedded curve'
    elif q.get('fullBasisEndpointRootCounts') and 0 in q['fullBasisEndpointRootCounts']:
        q['verdict']='literal endpoint absent from full basis'
    else:
        q['verdict']='full open cut not established'
    return q


out=[check(x) for x in json.load(sys.stdin)]
assert len(out)==12
assert sum(x['verdict']=='complete finite embedded curve' for x in out)==11
print(json.dumps(out,sort_keys=True,separators=(',',':')))
