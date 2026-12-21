from collections import Counter
from pathlib import Path
import json
import lzma
import sys

S=Path(sys.argv[1])
p=S/'EXP2130/check.py'
exec(compile(p.read_text().split('source=json.load(sys.stdin)',1)[0],str(p),'exec'),globals())

def plane(v,o,n):
    return dot(sub(v,o),n),F(1)

def standard_cyl(v,o,n,r):
    q=sub(v,o);a=cross(q,n)
    return dot(a,a)-r*r*dot(n,n),F(1)

def standard_cone(v,o,n,r,c,s):
    q=sub(v,o);h=dot(q,n);w=r*c+h*s;a=cross(q,n)
    assert dot(n,n)==1
    return c*c*dot(a,a)-w*w,w

def raw_affine_rows(A,X):
    Y=cross(A,X); d=dot(X,cross(Y,A))
    if not d:return None
    return [scale(a,1/d)for a in (cross(Y,A),cross(A,X),cross(X,Y))]

def raw_affine(v,o,rows,r,c=F(1),s=F(0)):
    x,y,z=[dot(sub(v,o),a)for a in rows];h=r*c+s*z
    return c*c*(x*x+y*y)-h*h,h

def ring_identity(fun,p,u,v):
    f,sign0=fun(p)
    a,ap=fun(add(p,u));b,bp=fun(sub(p,u))
    c,cp=fun(add(p,v));d,dp=fun(sub(p,v))
    m,mp=fun(add(add(p,u),v))
    fU=(a-b)/2; fV=(c-d)/2
    uu=(a+b)/2-f; vv=(c+d)/2-f
    uv=m-f-fU-fV-uu-vv
    wu=(ap-bp)/2;wv=(cp-dp)/2
    branch=sign0>=0 and sign0*sign0>=wu*wu+wv*wv
    exact=not (fU or fV or uv or uu-vv or f+uu) and branch
    if exact:
        for x,y in ((F(3,5),F(4,5)),(F(5,13),F(-12,13))):
            z=add(p,add(scale(u,x),scale(v,y)))
            e,j=fun(z)
            assert e==0 and j>=0
    return exact

prior=json.loads(lzma.open(S/'EXP2136/proof.json.xz').read())
want={(r['source'][0],r['face'],r['edge'],r['fin']):r for r in prior['rows']
      if r['status']=='positiveCoaxialCircleRadius' and not r['exactSavedRadius']}
assert len(want)==696
data=json.load(sys.stdin)
all0=Counter();classes={};proof=[]
for slot in data:
 for r in slot.get('rings',[]):
    key=(slot['h'],r['face'],r['edge'],r['fin'])
    if key not in want:continue
    g=want.pop(key)
    assert slot['expanded']==g['source'][4] and [slot['stream'],r['peer'],r['circle']]==[g['source'][3],g['peer'],g['circle']]
    cn=r['geom']; cs=r['ring']; pt=words(cs['centre']); n=words(cn['axis']); o=words(cn['pvec'])
    cr,=words(cs['radius']);rd,=words(cn['radius']);c,=words(cn['cos_half_angle']);s,=words(cn['sin_half_angle'])
    a=words(cs['x_axis']); b=cross(n,a)
    h=dot(sub(pt,o),n)
    R=rd+h*s/c
    assert R>0 and cr>0 and R!=cr and dot(a,a)==dot(b,b)==dot(n,n)==1 and dot(a,b)==0
    assert add(o,scale(n,h))==pt
    assert ring_identity(lambda x:standard_cone(x,o,n,rd,c,s),pt,scale(a,R),scale(b,R))
    assert not ring_identity(lambda x:standard_cone(x,o,n,rd,c,s),pt,scale(a,cr),scale(b,cr))
    _,type=r['peer'];p=r['peerGeom'];P=words(p['pvec'])
    counters=classes.setdefault(type,Counter());counters['records']+=1
    fn={}; ortho=None
    if type=='PLANE':
        N=words(p['normal']);assert any(N)
        fn['literalPlane']=lambda v:plane(v,P,N)
    else:
        N=words(p['axis']);X=words(p['x_axis']);RR,=words(p['radius'])
        assert dot(N,N)>0 and RR>=0
        ortho=dot(N,N)==dot(X,X)==1 and dot(N,X)==0
        raw=raw_affine_rows(N,X)
        if type=='CYLINDER':
            assert RR>0
            fn['axisLineCylinder']=lambda v:standard_cyl(v,P,N,RR)
            if raw is not None:fn['rawAffineCylinder']=lambda v:raw_affine(v,P,raw,RR)
        elif type=='CONE':
            Cc,=words(p['cos_half_angle']);Ss,=words(p['sin_half_angle'])
            assert Cc>0
            if dot(N,N)==1:fn['axisLineConeUnit']=lambda v:standard_cone(v,P,N,RR,Cc,Ss)
            if raw is not None:fn['rawAffineCone']=lambda v:raw_affine(v,P,raw,RR,Cc,Ss)
        else:raise AssertionError(type)
    checks=[]
    for mode,test in sorted(fn.items()):
        derived=ring_identity(test,pt,scale(a,R),scale(b,R))
        literal=ring_identity(test,pt,scale(a,cr),scale(b,cr))
        for k,v in [('derived',derived),('stored',literal),('neither',not derived and not literal)]:
            counters[mode+'_'+k]+=int(v)
            all0[mode+'_'+k]+=int(v)
        checks.append([mode,derived,literal])
    all0['records']+=1
    every=bool(checks) and all(q[1] for q in checks)
    all0['derivedUnderEveryCheckedInterpretation']+=every
    all0['storedUnderEveryCheckedInterpretation']+=bool(checks) and all(q[2] for q in checks)
    denominator=R.denominator
    for k in (2,5):
        while denominator%k==0:denominator//=k
    if every:
        all0['sharedRadiusBinary64']+=g['expectedBinary64']
        all0['sharedRadiusFiniteDecimal']+=denominator==1
    proof.append([*key,slot['code'],r['peer'],g['expectedBinary64'],ortho,checks,denominator==1])
assert not want and len(proof)==696
print(json.dumps(dict(all=all0,byPeer=classes,typedCases=proof),sort_keys=True,separators=(',',':')))
