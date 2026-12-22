from pathlib import Path
import sys
S=Path(sys.argv[1]);prior=Path(sys.argv[2])
src=(S/'EXP2422/check.py').read_text()
pre=src.split('out=[];counts=Counter()',1)[0]
a=pre.index('seed=');z=pre.index('rings=',a)
exec(compile(pre[:a]+pre[z:],'<checked-harmonics>', 'exec'),globals())
seed=prior.read_bytes()
assert sha256(seed).hexdigest()=="77cd6b796177b36d24298d3a599eb527b1dedf28e1deb57b2818b7d592001d52"
proof=json.loads(seed)
scope={(r['h'],r['edge']):r for r in proof['rows'] if any(r[k]=='endpoints compatible' for k in ('raw','geometric'))}
assert len(scope)==11
pins={(r['h'],r['edge']):r for r in json.loads((S/'EXP2413/proof.json').read_bytes())['rows']}
out=[];counts=Counter()
for src in json.load(sys.stdin):
    for z in src.get('rims',[]):
        k=(src['h'],z['edge']); q=scope.pop(k,None)
        if q is None:continue
        assert (z['status'],src['config'],src['expanded'],src['stream'],z['ellipse'])==(
            'joined',q['cfg'],q['frame'],q['stream'],q['ellipse'])
        assert src['stream']==pins[k]['stream']
        E=z['source']; C,N,X=(v(E,k) for k in ('centre','normal','x_axis'))
        Y=cross(N,X); Xg=tuple(x-n*dot(N,X)/dot(N,N) for x,n in zip(X,N,strict=True))
        assert dot(N,X) and dot(Y,Y) and dot(Xg,Xg) and not dot(Xg,N)
        a,=v(E,'major_radius');b,=v(E,'minor_radius');assert 0<b<=a
        models=[k for k in ('raw','geometric') if q[k]=='endpoints compatible']
        row=dict(h=src['h'],cfg=src['config'],code=src['code'],frame=src['expanded'],stream=src['stream'],
                 edge=z['edge'],ellipse=z['ellipse'],models=models,peers=[])
        for f,u in zip(z['uses'],q['rows'],strict=True):
            assert (f['fin'],f['vertex'])==(u['fin'],u['vertex'])
            s=f['surface']; r=dict(fin=f['fin'],face=f['face'],support=s['id'],kind=s['type'])
            row['peers'].append(r)
            counts[s['type']+' peers']+=1
            if s['type']!='CYLINDER':
                continue
            if f['owner']!=f['face']:
                c,cfg,g=rings[src['h'],s['id']]
                assert frames[src['h']]==(c,cfg,src['expanded'],src['stream'])
                assert c==src['code'] and cfg==src['config'] and g['sameBody']
                assert g['type']=='CYLINDER' and g['fate']['class']=='head-returning ring'
                assert g['owner'][0]==f['owner'] and f['face'] in g['faces']
                assert next(x[3] for x in g['scoped'] if x[0]==f['face'])==src['body']
                r['ownerScope']='same owned carrier ring'
            else:
                r['ownerScope']='actual FIN face is carrier owner'
            O,A=(v(s,k) for k in ('pvec','axis'));R,=v(s,'radius')
            assert R>0 and dot(A,A)>0
            r['literalUnitCylinderAxis']=dot(A,A)==1
            r['models']={}
            for name in models:
                D,nx,ny=(X,Q(1),Q(1)) if name=='raw' else (Xg,dot(Xg,Xg),dot(Y,Y))
                v0=identities(O,A,R,C,D,Y,a,b,nx,ny)
                r['models'][name]=dict(coefficientsZero=v0,status='whole carrier' if all(v0) else 'no open arc')
                counts[f"{name} {r['models'][name]['status']}"]+=1
                if r['literalUnitCylinderAxis']:
                    counts[f"{name} literal-unit {r['models'][name]['status']}"]+=1
        out.append(row)
assert not scope
print(json.dumps(dict(counts=counts,rows=out,prior=sha256(seed).hexdigest()),sort_keys=True,separators=(',',':')))
