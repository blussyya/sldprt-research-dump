from collections import Counter
from pathlib import Path
import json,sys
S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())

def passes(row,model):
    return all(min(u[model]['rangeSigns'])<=0<=max(u[model]['rangeSigns']) for u in row['vertices'])
prior={(r['h'],r['edge']):r for r in json.load(open(sys.argv[2]))['rows'] if passes(r,'geometric')}
assert len(prior)==22 and sum(passes(r,'raw') for r in prior.values())==14
def power_bin(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-int(q<F(2)**k)
def carrier(s,M,N,X,Y,a,b):
    row=dict(kind=s['type'],support=s['id'])
    if s['type']!='PLANE':return row|dict(state='not tested')
    P,D=[v(s,k) for k in ('pvec','normal')]
    if not sq(D):return row|dict(state='zero normal withheld')
    d=dot(sub(M,P),D)
    if not sq(cross(N,D)):
       return row|dict(state='parallel disjoint' if d else 'coincident',geometricContactCount=0 if d else 'whole carrier',
                       squaredPlaneSeparationMetresSquaredExponent=power_bin(d*d/sq(D)) if d else None)
    cf=a*a*dot(D,X)**2/sq(X)+b*b*dot(D,Y)**2/sq(Y)
    assert cf>0
    signD=sign(cf-d*d)
    return row|dict(state='nonparallel',geometricContactCount=2 if signD>0 else 1 if signD==0 else 0,
                    amplitudeSquaredMinusCentreDotSquaredSign=signD)
out=[]; c=Counter()
for z in json.load(sys.stdin):
    for e in z.get('rims',[]):
        q=prior.pop((z['h'],e['edge']),None)
        if q is None:continue
        assert e['ellipse']==q['ellipse'] and z['expanded']==q['frame'] and z['config']==q['i'] and e['status']=='joined'
        assert sorted((f['fin'],f['vertex']) for f in e['uses'])==sorted((f['fin'],f['vertex']) for f in q['vertices'])
        o=e['source']; M,N,X=(v(o,k) for k in ('centre','normal','x_axis'))
        a,=v(o,'major_radius');b,=v(o,'minor_radius')
        assert a>b>0 and sq(N)>0
        U=sub(X,mul(N,dot(N,X)/sq(N)));V=cross(N,U)
        assert sq(U)>0 and sq(V)>0
        supports=[dict(fin=f['fin'],face=f['face'],**carrier(f['surface'],M,N,U,V,a,b)) for f in e['uses']]
        c.update(f"{s['kind']}: {s['state']}" for s in supports)
        nonwhole=any(s['state'] in ('nonparallel','parallel disjoint') for s in supports)
        c['edges with proven no shared plane arc']+=nonwhole
        c['edges with both peer planes coincident']+=all(s['state']=='coincident' for s in supports)
        out.append(dict(h=z['h'],config=z['config'],code=z['code'],digest=z['expanded'],stream=z['stream'],edge=e['edge'],ellipse=e['ellipse'],
                        priorRawEndpointCompatible=passes(q,'raw'),sameLiteralPlaneAsRawAffine=dot(N,X)==0,supports=supports))
assert not prior
print(json.dumps(dict(counts=c,rows=out),sort_keys=True,separators=(',',':')))
