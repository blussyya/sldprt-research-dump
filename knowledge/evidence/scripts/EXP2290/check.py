from pathlib import Path
from itertools import product
from collections import Counter
from math import isqrt
import sys

S=Path(sys.argv[1])
p=S/'EXP2106/check.py'; text=p.read_text()
exec(compile(text[:text.index('# Fixed synthetic plane')],str(p),'exec'),globals())
P=json.loads((S/'EXP2106/final.json').read_bytes())

def ident(x):return x['h'],x['stream'],x['frame'],x['curve']
wanted={ident(x):x for x in P['rows']}
assert len(wanted)==42 and P['distinctStrictJointXYZ']==8

def signedcell(x):
    a,b=cell(x)
    if word(x)==0:
        return (a,0) if x[0]&128 else (0,b)
    return a,b

def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))

def scale(k,x):
    return tuple(k*a for a in x)

def add(x,y):
    return tuple(a+b for a,b in zip(x,y,strict=True))

def sqrt_exact(x):
    if x<=0:return None
    a,b=isqrt(x.numerator),isqrt(x.denominator)
    if a*a==x.numerator and b*b==x.denominator:return Q(a,b)

def chart_models(O,N,X):
    M=dot(N,N)
    if M<=0 or not dot(X,X):return {},dict(nonzeroNormal=bool(M),nonzeroReference=bool(dot(X,X)))
    Y=cross(N,X)
    J=sub(X,scale(dot(X,N)/M,N))
    n,j,y=(sqrt_exact(dot(q,q)) for q in (N,J,Y))
    flags=dict(unitNormal=M==1,unitReference=dot(X,X)==1,transversePerpendicular=dot(N,X)==0,
               exactRationalNormalization=bool(n and j and y))
    R={}
    if dot(X,N)==0 and dot(Y,Y):R['rawAffine']=(O,X,Y)
    if dot(J,J) and dot(Y,Y):R['projectedAffine']=(O,J,Y)
    if n and j and y:R['normalizedGeometric']=(O,scale(1/j,J),scale(1/y,Y))
    return R,flags

def clip(P,J):
    def eval(x):return dot(J[:2],x)+J[2]
    R=[]
    for a,b in zip(P,P[1:]+P[:1],strict=True):
        u,v=eval(a),eval(b)
        if u>=0:R.append(a)
        if u*v<0:R.append(add(a,scale(u/(u-v),sub(b,a))))
    return list(dict.fromkeys(R))

def evaluate(B,UV,OXY,cone):
    O,X,Y=OXY
    C,A,R,w=cone
    s,t=UV
    poly=[(s[0],t[0]),(s[1],t[0]),(s[1],t[1]),(s[0],t[1])]
    I=[I for k,(l,h) in enumerate(B) for I in ((X[k],Y[k],O[k]-l),(-X[k],-Y[k],h-O[k]))]
    for i in I:
        poly=clip(poly,i)
        if not poly:return dict(verdict='xyzCellDisjoint')
    def point(p):return add(O,add(scale(p[0],X),scale(p[1],Y)))
    def is_inside(p,strict=False):
        ck=(lambda lo,x,hi:lo<x<hi) if strict else (lambda lo,x,hi:lo<=x<=hi)
        return all(ck(lo,x,hi) for x,(lo,hi) in zip(p,UV,strict=True)) and all(
            ck(lo,x,hi) for x,(lo,hi) in zip(point(p),B,strict=True))
    assert all(is_inside(x) for x in poly)
    D=sub(O,C);z0=dot(D,A);zx=dot(X,A);zy=dot(Y,A);R0=R+w*z0
    R1=w*zx;R2=w*zy
    def radius(p):return R0+R1*p[0]+R2*p[1]
    if min(map(radius,poly))<=0:return dict(verdict='radiusNonpositiveOrCrosses')
    aa=dot(X,X)-zx*zx-R1*R1
    bb=dot(X,Y)-zx*zy-R1*R2
    cc=dot(Y,Y)-zy*zy-R2*R2
    ll=dot(D,X)-z0*zx-R0*R1
    mm=dot(D,Y)-z0*zy-R0*R2
    dd=dot(D,D)-z0*z0-R0*R0
    def g(x):
        u,v=x
        return aa*u*u+2*bb*u*v+cc*v*v+2*ll*u+2*mm*v+dd
    values=set(poly)
    for a,b in zip(poly,poly[1:]+poly[:1],strict=True):
        dx,dy=sub(b,a)
        qq=aa*dx*dx+2*bb*dx*dy+cc*dy*dy
        pp=(aa*a[0]+bb*a[1]+ll)*dx+(bb*a[0]+cc*a[1]+mm)*dy
        if qq and 0<-pp/qq<1:values.add(add(a,scale(-pp/qq,(dx,dy))))
    det=aa*cc-bb*bb
    if det:
        s=((bb*mm-cc*ll)/det,(bb*ll-aa*mm)/det)
        if is_inside(s):values.add(s)
    # When the Hessian is singular, an interior stationary ridge extends
    # to the polygon boundary. Vertices and edge stationary points suffice.
    lo=min(values,key=lambda q:(g(q),q))
    hi=max(values,key=lambda q:(g(q),q))
    vl,vh=g(lo),g(hi)
    cent=tuple(sum(q[i] for q in poly)/len(poly) for i in range(2))
    D=dict(vertexCount=len(poly),extremaSigns=[(vl>0)-(vl<0),(vh>0)-(vh<0)],
           strictIntersectionOfCells=is_inside(cent,strict=True))
    if vl>0 or vh<0:return D|dict(verdict='literalConeExcluded')
    if vl<0<vh and D['strictIntersectionOfCells']:
        for k in (8,16,32,64):
            z=[add(scale(1-Q(1,2**k),x),scale(Q(1,2**k),cent)) for x in (lo,hi)]
            assert all(is_inside(x,strict=True) and radius(x)>0 for x in z)
            if g(z[0])<0<g(z[1]):return D|dict(verdict='strictJointBracket')
    if any(g(x)==0 and is_inside(x,strict=True) for x in values|{cent}):
        return D|dict(verdict='strictExactRationalPoint')
    return D|dict(verdict='closedCellsNotExcluded')

def sqrt_outward(q):
    v=sqrt_exact(q)
    if v:return v,v
    scale=2**192
    z=isqrt(q.numerator*scale**2//q.denominator)
    lo,hi=Q(z,scale),Q(z+1,scale)
    assert 0<lo and lo*lo<q<hi*hi
    return lo,hi

def transported_interval(bounds,length,inner=False):
    l,h=bounds
    s,t=length
    lo=[l/s,l/t];hi=[h/s,h/t]
    return (max(lo),min(hi)) if inner else (min(lo),max(hi))

def normalized_cell(U,B,ch,cone):
    O,X,Y=ch
    lengths=tuple(sqrt_outward(dot(a,a)) for a in (X,Y))
    outer=[transported_interval(x,y) for x,y in zip(U,lengths,strict=True)]
    inner=[transported_interval(x,y,inner=True) for x,y in zip(U,lengths,strict=True)]
    a=evaluate(B,outer,ch,cone)
    b=evaluate(B,inner,ch,cone) if all(l<h for l,h in inner) else dict(verdict='noStrictRationalInnerRectangle')
    assert a['verdict'] not in ('xyzCellDisjoint','literalConeExcluded') or b['verdict'] not in ('strictJointBracket','strictExactRationalPoint')
    return dict(outer=a,inner=b)

def center_test(UV,B,ch,N,cone):
    O,X,Y=ch
    p=add(O,add(scale(UV[0],X),scale(UV[1],Y)))
    assert dot(N,sub(p,O))==0
    C,A,R,w=cone
    D=sub(p,C); z=dot(D,A); q=R+w*z
    if not all(lo<=x<=hi for x,(lo,hi) in zip(p,B,strict=True)):return 'xyzCellDisjoint'
    if q<=0:return 'radiusNonpositive'
    if dot(D,D)-z*z-q*q!=0:return 'literalConeMiss'
    return 'exactCommonPoint'

Z=Q(0);O=(Z,Z,Z);X=(Q(1),Z,Z);Y=(Z,Q(1),Z);A=(Z,Z,Q(1))
B=((Q(9,10),Q(11,10)),(Q(-1,10),Q(1,10)),(Q(-1,10),Q(1,10)))
U=(B[0],B[1])
assert evaluate(B,U,(O,X,Y),(O,A,Q(1),Q(1)))['verdict']=='strictJointBracket'
assert evaluate(B,U,(O,X,Y),(O,A,Q(2),Q(1)))['verdict']=='literalConeExcluded'
assert evaluate(B,((Q(2),Q(3)),B[1]),(O,X,Y),(O,A,Q(1),Q(1)))['verdict']=='xyzCellDisjoint'

files=json.load(sys.stdin)
out=[]
C=Counter()
for f in files:
    # The alternative model must be another independently parsed same-frame PLANE.
    planes={r['plane']['index']:r['plane'] for r in f['list']}
    for r in f['list']:
        prior=wanted.pop(ident(f|r))
        assert [prior[k] for k in ('bytes','companion','chart','cone','plane')]==[
            r['bytes'],r['companion'],r['chart'],r['cone']['index'],r['plane']['index']]
        A=vals(r['cone']['A']);R,=vals(r['cone']['R']);si,=vals(r['cone']['sin']);co,=vals(r['cone']['cos'])
        pc=vals(r['cone']['O'])
        N,X,O=map(vals,[r['plane']['N'],r['plane']['X'],r['plane']['O']])
        xyz=bits(r['xyz']); uv=bits(r['uv'][2]); start=r['uv'][0]
        for j,p in enumerate(prior.get('rows',[])):
            if not(p.get('jointExistsFromPlaneSignBracket') and p.get('ownsCoarseWord')):continue
            assert dot(A,A)==1 and R>0 and si and co>0
            x=xyz[3*j:3*j+3];q=uv[4*j:4*j+2]
            assert p['limitEcho']==[['end','L']]
            end,=[v for v in r['limits'] if v and v['side']=='end']
            assert end['type']=='L' and tuple(bits(end['xyz']))==x
            assert all(word(w) is not None for w in (*q,*x))
            B=list(map(signedcell,x))
            slot=[start+32*j+k for k in (0,8)]
            coarse=[any(lo<=a and a+8<=hi for lo,hi in r['coarse']) for a in slot]
            R0=dict(h=f['h'],stream=f['stream'],frame=f['frame'],curve=r['curve'],companion=r['companion'],
                chart=r['chart'],cone=r['cone']['index'],plane=r['plane']['index'],endLimit=end['index'],
                chartRow=j,companionSlots=slot,priorCoarse=coarse)
            out.append(R0)
            models,flags=chart_models(O,N,X)
            R0['frameFlags']=flags;R0['model']={}
            cone=(pc,A,R,si/co)
            if not flags.get('exactRationalNormalization') and 'projectedAffine' in models:
                ch=models['projectedAffine']
                W={}
                for swap,sx,sy in product((False,True),(1,-1),(1,-1)):
                    Z=q[::-1] if swap else q
                    uv0=[tuple(sorted(sgn*Y for Y in signedcell(x))) for sgn,x in zip((sx,sy),Z,strict=True)]
                    label=('swap' if swap else 'unswapped')+' '+str(sx)+' '+str(sy)
                    W[label]=normalized_cell(uv0,B,ch,cone)
                U=list(map(signedcell,q))
                R0['unitScaledEnclosure']=dict(models=W,reversedConeSlope=normalized_cell(U,B,ch,(pc,A,R,-si/co)))
                wrong=Counter()
                for z,p0 in planes.items():
                    if z==r['plane']['index']:continue
                    V,_=chart_models(*map(vals,[p0['O'],p0['N'],p0['X']]))
                    if 'projectedAffine' in V:
                        answer=normalized_cell(U,B,V['projectedAffine'],cone)
                        wrong[answer['outer']['verdict']+'/'+answer['inner']['verdict']]+=1
                    else:wrong['noncanonicalAlternate']+=1
                R0['unitScaledEnclosure']['differentPlaneOwner']=wrong
                d=W['unswapped 1 1']
                C['unitScaled:outer:'+d['outer']['verdict']]+=1
                C['unitScaled:inner:'+d['inner']['verdict']]+=1
            for name,ch in models.items():
                d={}
                for swap,sx,sy in product((False,True),(1,-1),(1,-1)):
                    Z=q[::-1] if swap else q
                    v=[sgn*word(w) for sgn,w in zip((sx,sy),Z,strict=True)]
                    uv0=[tuple(sorted(sgn*Y for Y in signedcell(x))) for sgn,x in zip((sx,sy),Z,strict=True)]
                    label=('swap' if swap else 'unswapped')+' '+str(sx)+' '+str(sy)
                    d[label]=[center_test(v,B,ch,N,cone),evaluate(B,uv0,ch,cone)]
                R0['model'][name]=d
                U=list(map(signedcell,q))
                R0.setdefault('reversedConeSlope',{})[name]=evaluate(B,U,ch,(pc,A,R,-si/co))
                other=Counter()
                for z,p0 in planes.items():
                    if z==r['plane']['index']:continue
                    V,_=chart_models(*map(vals,[p0['O'],p0['N'],p0['X']]))
                    if name in V:other[evaluate(B,U,V[name],cone)['verdict']]+=1
                    else:other['noncanonicalAlternate']+=1
                R0.setdefault('differentPlaneOwner',{})[name]=other
                C[name+':center:'+d['unswapped 1 1'][0]]+=1
                C[name+':cells:'+d['unswapped 1 1'][1]['verdict']]+=1
assert not wanted and len(out)==8
print(json.dumps(dict(counts=C,rows=sorted(out,key=lambda r:(r['h'],r['curve'],r['chartRow']))),sort_keys=True,separators=(',',':')))
