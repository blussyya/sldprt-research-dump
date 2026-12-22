from pathlib import Path
import json
import sys
S=Path(sys.argv[1])
p=S/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'),globals())
folder=Path(sys.argv[2]).parent
prior=json.loads((folder/'edge-proof.json').read_bytes())
surface=json.loads((folder/'surface-proof.json').read_bytes())
r,=json.load(sys.stdin)
assert [r[k] for k in ('h','frame','edge','trim','basis','body')]==[prior[k] for k in ('h','frame','edge','trim','basis','body')]
assert (surface['h'],surface['frame'],surface['surface'])==(r['h'],r['frame'],r['peerBasisSupportFields'][0][0])
((pid,raw),)=r['basisPlane']
O,N=map(F,raw)
P=next(s for s in r['sides'] if s['support']=='PLANE')
A,B=map(F,P['plane'])
assert pid==171 and P['surface']==221 and inner(N,N)>0 and not any(cross(N,B)) and not inner(diff(O,A),B)
T=list(map(F,r['xyz']));V=[F(q['finPoint']) for q in r['sides']]
def residual(p):
    z=inner(diff(p,O),N)
    return dict(sign=cmp(z),squaredGivenPlaneDistance=z*z/inner(N,N))
def verdict(p):
    v=residual(p); q=v.pop('squaredGivenPlaneDistance')
    return v|dict(distanceMetreBin=floorbin(q) if q else None)
C=[];ans=[]
for q in r['chartLinks']:
    if 'hvec' not in q:ans.append(q);continue
    x=F(q['hvec']);rows=[x[i:i+3] for i in range(0,len(x),3)]
    assert len(rows)==q['count'] and all(a is not None for v in rows for a in v)
    k={a:q[a] for a in ('role','id','count','tag') if a in q}
    if q['role']=='chart':
        C=rows
        k.update({a:q[a][2] for a in ('baseParameter','baseScale','chordal','angular')})
        k['firstTrimIsBaseParameter']=F(q['baseParameter'])==F(r['par'][0])
    k.update(positionsOffBasisPlane=[i for i,x in enumerate(rows) if residual(x)['sign']],
             trimXYZMatches=[[i for i,x in enumerate(rows) if x==y] for y in T],
             vertexXYZMatches=[[i for i,x in enumerate(rows) if x==y] for y in V])
    if q['role']!='chart':
        k['equalTerminalChartRows']=[[i for i,p in enumerate(C) if p==x] for x in rows]
        k['rowPlaneVerdicts']=list(map(verdict,rows))
    ans.append(k)
obstruction=[verdict(x) for x in T]
assert obstruction[0]['sign'] and not obstruction[1]['sign'] and T[0]==V[0]
out=dict(h=r['h'],frame=r['frame'],edge=r['edge'],trim=r['trim'],basis=r['basis'],basisOwner=r['basisBodyOwner'],companion=r['companion'],
        chartAndLimits=ans,trimPlaneVerdicts=obstruction,actualVertexPlaneVerdicts=list(map(verdict,V)),trimParameterWords=[p[2] for p in r['par']],
        firstSavedTrimEqualsActualVertex=T[0]==V[0],basisSurface=r['peerBasisSupportFields'],countedSplineSource=surface['axes'])
print(json.dumps(out,sort_keys=True,separators=(',',':')))
