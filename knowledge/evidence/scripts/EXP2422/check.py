from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1]); prior=Path(sys.argv[2])
p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
seed=prior.read_bytes()
assert sha256(seed).hexdigest()=='0b7885df7f6ae4a9be38319cf09b65c254600d1aec90a7e4a782a36100b6c098'
scope={(r['h'],r['edge']):r for r in json.loads(seed)['rows']
       if all(z['geometric']['rangeSigns'][0]<=0<=z['geometric']['rangeSigns'][1] for z in r['vertices'])}
assert len(scope)==22
pins={(r['h'],r['edge']):r for r in json.loads((S/'EXP2413/proof.json').read_bytes())['rows']}

rings={}; frames={}
for group in ('original','net'):
    g=json.load(lzma.open(S/'EXP2309'/(group+'.json.xz')))
    frames.update({h:(c,cfg,frm,stream) for h,c,cfg,frm,stream,*_ in g['frames']})
    rings.update({(h,x['id']):(c,cfg,x) for h,c,cfg,x in g['rows']})

def identities(O,A,R,C,X,Y,a,b,nx,ny):
    D=cross(sub(C,O),A); U=cross(X,A); V=cross(Y,A)
    pp=dot(U,U)*a*a/nx; qq=dot(V,V)*b*b/ny
    base=dot(D,D)-R*R*dot(A,A)
    d0=base+(pp+qq)/2
    features=[d0,dot(D,U),dot(D,V),(pp-qq)/2,dot(U,V)]
    # The odd parts of the four cardinal samples and the mixed part at (3/5, 4/5)
    # are tested apart from their strictly positive axis-scale factors.
    probe=[base+pp,base+qq,dot(D,U),dot(D,V),dot(U,V)]
    assert all(x==0 for x in features)==all(x==0 for x in probe)
    return [not x for x in features]

def both(O,A,R,C,X,Y,a,b):
    xx,yy=dot(X,X),dot(Y,Y)
    assert xx and yy and 0<b<=a and R>0 and dot(A,A)>0
    return dict(geometric=identities(O,A,R,C,X,Y,a,b,xx,yy),
                raw=identities(O,A,R,C,X,Y,a,b,Q(1),Q(1)))

O=(Q(0),)*3; A=(Q(0),Q(0),Q(1))
X=(Q(1),Q(0),Q(0)); Y=(Q(0),Q(1),Q(0))
assert all(both(O,A,Q(2),O,X,Y,Q(2),Q(2))['geometric'])
assert not all(both(O,A,Q(2),O,X,Y,Q(2),Q(1))['geometric'])
assert not all(both(O,A,Q(2),(Q(1),Q(0),Q(0)),X,Y,Q(2),Q(2))['geometric'])

out=[];counts=Counter()
for src in json.load(sys.stdin):
    for z in src.get('rims',[]):
        q=scope.pop((src['h'],z['edge']),None)
        if q is None:continue
        assert (z['status'],src['config'],src['expanded'],src['stream'],z['ellipse'])==(
            'joined',q['i'],q['frame'],pins[src['h'],z['edge']]['stream'],q['ellipse'])
        E=z['source']; C,N,X=(v(E,k)for k in ('centre','normal','x_axis'))
        Y=cross(N,X)
        a,=v(E,'major_radius');b,=v(E,'minor_radius')
        assert not dot(X,N) and dot(N,N) and dot(X,X) and dot(Y,Y)
        row=dict(h=src['h'],group=src['group'],cfg=src['config'],code=src['code'],frame=src['expanded'],
                 stream=src['stream'],edge=z['edge'],ellipse=z['ellipse'],peers=[])
        for f,u in zip(z['uses'],q['vertices'],strict=True):
            assert (f['fin'],f['vertex'])==(u['fin'],u['vertex'])
            s=f['surface']
            r=dict(fin=f['fin'],face=f['face'],support=s['id'],kind=s['type'])
            row['peers'].append(r)
            counts['uses']+=1
            if s['type']!='CYLINDER':
                counts['outsideCylinderScope']+=1
                continue
            if f['owner']!=f['face']:
                c,cfg,g=rings[src['h'],s['id']]
                assert frames[src['h']]==(c,cfg,src['expanded'],src['stream'])
                assert c==src['code'] and cfg==src['config'] and g['sameBody']
                assert g['type']=='CYLINDER' and g['fate']['class']=='head-returning ring'
                assert g['owner'][0]==f['owner'] and f['face'] in g['faces']
                assert next(x[3] for x in g['scoped'] if x[0]==f['face'])==src['body']
                r['ownerScope']='same owned carrier ring'
                counts['literalSharedRing']+=1
            else:
                r['ownerScope']='actual FIN face is carrier owner'
                counts['literalDirectOwner']+=1
            O,A=(v(s,k)for k in ('pvec','axis'))
            R,=v(s,'radius'); assert R>0 and dot(A,A)
            r['literalUnitCylinderAxis']=dot(A,A)==1
            r['ellipseIdentityCoefficientsZero']=B=both(O,A,R,C,X,Y,a,b)
            for name in B:
                state='wholeLocus' if all(B[name]) else 'noCommonOpenArc'
                r[name]=state
                counts[name+state]+=1
                if r['literalUnitCylinderAxis']:
                    counts['literalUnit'+name+state]+=1
        out.append(row)
assert not scope
print(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':')))
