from collections import Counter
from pathlib import Path
import json,sys
S=Path(sys.argv[1]); p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())

tests={'geometric':10,'raw':5}
def modes(r):return [k for k in tests if r[k]=='endpoints compatible']
prior={(r['h'],r['edge']):r for r in json.load(open(sys.argv[2]))['rows'] if modes(r)}
assert len(prior)==11 and Counter(k for r in prior.values() for k in modes(r))==tests
def bin2(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-int(q<F(2)**k)
def plane(M,N,U,V,a,b,model,P,D):
    if not sq(D):return dict(status='zero normal withheld')
    d=dot(sub(M,P),D)
    if not sq(cross(N,D)):
        if not d:return dict(status='coincident',contacts='whole carrier')
        return dict(status='parallel distinct',contacts=0,
                    squaredPlaneGapMetresSquaredBin=bin2(d*d/sq(D)),centreSign=sign(d))
    B=a*a*dot(U,D)**2/(sq(U) if model=='geometric' else 1)+b*b*dot(V,D)**2/(sq(V) if model=='geometric' else 1)
    assert B>0
    return dict(status='transverse',contacts={-1:0,0:1,1:2}[sign(B-d*d)],discriminantSign=sign(B-d*d))

stats=Counter();out=[]
for z in json.load(sys.stdin):
    for e in z.get('rims',[]):
        q=prior.pop((z['h'],e['edge']),None)
        if q is None:continue
        assert (z['config'],z['expanded'],z['stream'],e['ellipse'],e['status'])==(q['cfg'],q['frame'],q['stream'],q['ellipse'],'joined')
        assert sorted((u['fin'],u['vertex']) for u in e['uses'])==sorted((u['fin'],u['vertex']) for u in q['rows'])
        o=e['source']; M,N,X=(v(o,k) for k in ('centre','normal','x_axis'))
        a,=v(o,'major_radius');b,=v(o,'minor_radius')
        W=cross(N,X)
        assert a>b>0 and sq(N) and sq(W) and dot(N,X)!=0
        A=sub(X,mul(N,dot(X,N)/sq(N)))
        C=cross(X,W)
        assert sq(A)>0 and sq(C)>0 and sq(cross(N,C))>0
        peers=[]
        for u in e['uses']:
            s=u['surface']; row=dict(fin=u['fin'],face=u['face'],support=s['id'],kind=s['type'])
            if s['type']=='PLANE':
                P,D=(v(s,k) for k in ('pvec','normal'))
                row['modelResults']={}
                for k in modes(q):
                    T,U=(N,A) if k=='geometric' else (C,X)
                    check=plane(M,T,U,W,a,b,k,P,D)
                    stats[(k+' '+check['status'])]+=1
                    row['modelResults'][k]=check
            else:
                row['status']='not tested'
            stats[s['type']+' peer uses']+=1
            peers.append(row)
        out.append(dict(h=z['h'],cfg=z['config'],code=z['code'],digest=z['expanded'],stream=z['stream'],
                        edge=e['edge'],ellipse=e['ellipse'],models=modes(q),peers=peers))
assert not prior
print(json.dumps(dict(counts=stats,rows=out),sort_keys=True,separators=(',',':')))
