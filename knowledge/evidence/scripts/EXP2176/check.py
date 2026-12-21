from collections import Counter,defaultdict
from pathlib import Path
import json
import sys

S=Path(sys.argv[1])
p=S/'EXP2157/check.py'
exec(compile(p.read_text().split('old=json.load',1)[0],str(p),'exec'),globals())
old=json.load(open(S/'EXP2172/proof.json'))
need={(z['h'],r['edge']):r for z in old['sources'] for r in z['rows'] if r['status']=='ellipseFrameWithheld'}
assert len(need)==177
C=Counter();fam=defaultdict(Counter);out=[];miter=Counter()

def direction(ch):
    assert ch in ('+','-')
    return 1 if ch=='+' else -1
def arc(a,b,s,x,y):
    g=a[0]*b[1]-a[1]*b[0]
    w=a[0]*b[0]*x+a[1]*b[1]*y
    if not g:
        assert w in (-1,1)
        return 'halfTurn' if w==-1 else 'samePoint'
    return 'shorterThanHalf' if g*s>0 else 'longerThanHalf'

for z in json.load(sys.stdin):
 for r in z['rims']:
    k=(z['h'],r['edge'])
    if k not in need:continue
    q=need.pop(k)
    assert r['status']=='joined' and len(r['uses'])==2 and r['ellipse']==q['ellipse']
    a=r['source']
    M,N,X=(v(a,key)for key in ('centre','normal','x_axis'))
    Y=cross(N,X);m,=v(a,'major_radius');n,=v(a,'minor_radius')
    assert not ortho(N,X)
    row=dict(h=z['h'],edge=r['edge'],ellipse=r['ellipse'],frame=z['expanded'],stream=z['stream'],
             code=z['code'],config=z['config'],miterControl=q['e2148Source'])
    if m<=n or n<=0 or sq(X)==0 or sq(Y)==0:row['status']='singularOrNonOrdered';out.append(row);continue
    P=[[F(struct.unpack('>d',bytes.fromhex(w))[0])for w in f['point']]for f in r['uses']]
    assert P[0]!=P[1]
    p0=[sub(p,M)for p in P]
    uu,vv=mul(X,m),mul(Y,n)
    k0=F(1,sq(X));k1=F(1,sq(Y))
    uv=[(dot(p,X)/m,dot(p,Y)/n)for p in p0]
    raw=[(x*k0,y*k1)for x,y in uv]
    rawPoint=[add(mul(uu,u),mul(vv,v0))==p and u*u+v0*v0==1 for p,(u,v0) in zip(p0,raw)]
    geook=not dot(N,X)
    geoPoint=[not dot(p,N) and x*x*k0+y*y*k1==1 for p,(x,y) in zip(p0,uv)] if geook else None
    ringUses=[]
    for f in r['uses']:
        S0=f['surface']
        g=evaluate(S0,M,N,uu,vv,k0,k1) if geook else 'referenceNotInSavedPlane'
        br=evaluate(S0,M,N,uu,vv,F(1),F(1))
        ar=evaluate(S0,M,N,uu,vv,F(1),F(1),True)
        ringUses.append(dict(fin=f['fin'],face=f['face'],surface=S0['id'],kind=S0['type'],
                             geometric=g,rawWithGeometricCarrier=br,rawWithRawCarrier=ar))
        for m0,v0 in (('geometric',g),('rawWithGeometricCarrier',br),('rawWithRawCarrier',ar)):
            fam[m0][v0]+=1
    wantSenses=[direction(r['curveSense'])*direction(f['finSense'])for f in r['uses']]
    assert wantSenses[0]==-wantSenses[1]
    modes={}
    for mode,Fv,weight,points in (('geometric',uv,(k0,k1),geoPoint),
            ('rawWithGeometricCarrier',raw,(F(1),F(1)),rawPoint),
            ('rawWithRawCarrier',raw,(F(1),F(1)),rawPoint)):
        exactPoints=points is not None and all(points);exactSupports=all(u[mode]=='exactRing' for u in ringUses)
        if exactPoints and exactSupports:
            p0,p1=Fv
            q0=arc(p1,p0,wantSenses[0],*weight)
            assert q0==arc(p0,p1,wantSenses[1],*weight) and q0!='samePoint'
            modes[mode]=q0;C[mode+'_exactSimpleArc']+=1
        C[mode+'_bothPoints']+=exactPoints
        C[mode+'_bothSupports']+=exactSupports
    if q['e2148Source']:
        miter['cases']+=1
        miter['matchesGeometricEndpointsButNotSupports']+=geoPoint is not None and all(geoPoint) and not all(u['geometric']=='exactRing'for u in ringUses)
        miter['rawEndpointRefusal']+=not any(rawPoint)
    row.update(uses=ringUses,actualRawPointMembership=rawPoint,actualGeometricPointMembership=geoPoint,
               simpleArcUnderModel=modes,status='tested')
    out.append(row)
assert not need and len(out)==177
print(json.dumps(dict(counts=C,supportClasses=fam,miter=miter,results=out),sort_keys=True,separators=(',',':')))
