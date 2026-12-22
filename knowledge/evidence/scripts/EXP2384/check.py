from pathlib import Path
import sys

S,D,T=map(Path,sys.argv[1:4]); E=D.parent/'EXP2370'
if not E.exists(): E=D.parent/'e2370'
p=(E/'check.py').resolve()
exec(compile(p.read_text().split('\nassertions()')[0],str(p),'exec'),globals())
E=D;T=Path(sys.argv[3])
assertions()
r, = json.loads((T / 'net').read_bytes())
a, = r['cases']
proof=json.loads((D/'proof.json').read_bytes())
assert a['edge']==proof['edge'] and a['chart']==proof['chart']
assert r['h']==proof['h'] and r['digest']==proof['frame'] and r['streamDigest']==proof['stream']
P, A, (radius,) = [tuple(x for x,_ in row) for row in parse(a['support'][0][2],exact)]
O, N, (base,), (sn,), (cs,) = [tuple(x for x,_ in row) for row in parse(a['support'][1][2],exact)]

def inner(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def cross(u,v):return tuple(u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3))
V=cross(A,N)
assert all(inner(x,x)==1 and all(v in (-1,0,1) for v in x) for x in (A,N,V))
assert inner(A,N)==0

def cart(box,o,frame):
    return tuple(minus(dot(box,tuple((q,q) for q in e)),(inner(o,e),inner(o,e))) for e in frame)

def need(point):
    x,y,_=cart(point,P,(N,V,A))
    axial,l,z=cart(point,O,(N,V,A))
    q=root(plus(square(x),square(y)))
    m=minus(root(plus(square(l),square(z))),times((sn/cs,sn/cs),axial))
    return [q,m]

def clip(a,b):
    l,h=common([a],[b])[0]
    return (l,h) if l<=h else None

def stats(q,saved):
    d=clip(q,saved)
    y=minus(q,saved)
    return [d is None, saved[0]<q[0]<=q[1]<saved[1],describe(y)]

R=[cell(a['support'][0][2][2]),cell(a['support'][1][2][2])]
rows=[]
intervals=[]
for f in a['faces']:
    l=need(parse([f['words']],exact)[0])
    q=need(parse([f['words']],cell)[0])
    assert all(w[0]<=v[0]<=v[1]<=w[1] for w,v in zip(q,l,strict=True))
    rows.append(dict(fin=f['fin'],literal=[stats(u,v) for u,v in zip(l,R,strict=True)],
                     allowingXYZ=[stats(u,v) for u,v in zip(q,R,strict=True)]))
    intervals.append([q,l])
co=[]
for variant in (0,1):
    p,q=[i[variant] for i in intervals]
    res=[]
    for a0,b0,src in zip(p,q,R,strict=True):
        k=clip(a0,b0)
        yes=k is not None
        res.append([yes,yes and clip(k,src) is not None,describe(minus(a0,b0))])
    co.append(res)

slope=sn/cs
signs=[]
q2=[]
lohi=[]
source_boxes=[]
for f in a['faces']:
    f64=parse([f['words']],exact)[0]
    XYZ=parse([f['words']],cell)[0]
    x,y,z=cart(f64,P,(N,V,A))
    q2.append(x[0]*x[0]+y[0]*y[0])
    axial,l,own_z=cart(XYZ,O,(N,V,A))
    a0,L0,_=cart(f64,O,(N,V,A))
    assert a0[0]==a0[1] and L0[0]==L0[1]
    lv=L0[0]
    c=slope*a0[0]
    Z0,Z1=own_z
    assert Z0*Z1>0
    sg=polarity(own_z)
    signs.append(sg)
    p2,q2z=sorted((lv*lv+Z0*Z0,lv*lv+Z1*Z1))
    rootlo,rootup=root((p2,p2)),root((q2z,q2z))
    inner_r=(rootlo[1]-c,rootup[0]-c)
    outer_r=(rootlo[0]-c,rootup[1]-c)
    assert outer_r[0]<=inner_r[0]<inner_r[1]<=outer_r[1]
    lohi.append([inner_r,outer_r])
    source_boxes.append([lv,c,sg,own_z])
assert q2[0]==q2[1] and R[0][0]**2<q2[0]<R[0][1]**2
inside=clip(lohi[0][0],lohi[1][0])
outside=clip(lohi[0][1],lohi[1][1])
mid=clip(inside,R[1]) if inside else None
outer=clip(outside,R[1]) if outside else None
if mid and mid[0]<mid[1]:
    Q0=(mid[0]+mid[1])/2
    verdict='strict common radius and axial-cell witness'
    assert R[1][0]<Q0<R[1][1]
    sign_points=[]
    for lv,c,sg,z in source_boxes:
        rhat=Q0+c
        delta=rhat*rhat-lv*lv
        assert rhat>0 and delta>0
        w0,w1=root((delta,delta))
        bound=(w0,w1) if sg>0 else (-w1,-w0)
        assert z[0]<bound[0]<=bound[1]<z[1]
        sign_points.append(sg)
else:
    Q0=None
    sign_points=[]
    verdict='excluded with transverse coordinates fixed' if outer is None else 'undecided with transverse coordinates fixed'

model=[]
for f in a['faces']:
    obs=parse([f['words']],cell)[0]
    X,Y,_=cart(obs,P,(N,V,A))
    _,_,Z=cart(obs,O,(N,V,A))
    sy=polarity(Y);sz=polarity(Z)
    assert sy and sz
    K,L=[inner(tuple(q-v for q,v in zip(P,O,strict=True)),k) for k in (N,V)]
    model.append((X,Y,Z,sy,sz,K,L))


def exact_cone_radius_box(square_radius,m,j):
    X,Y,Z,sy,sz,K,L=m
    x=X[0]+Q(j,64)*(X[1]-X[0])
    disk=square_radius-x*x
    if disk<=0:return None
    y=root((disk,disk))
    if sy<0:y=(-y[1],-y[0])
    if not (Y[0]<y[0]<=y[1]<Y[1]):return None
    Lc=plus(y,(L,L))
    zlo,zhi=sorted(Z,key=abs)
    a=plus(square(Lc),(zlo*zlo,zlo*zlo))
    b=plus(square(Lc),(zhi*zhi,zhi*zhi))
    c=slope*(K+x)
    i=(root(a)[1]-c,root(b)[0]-c)
    return (i,x,y) if i[0]<i[1] else None


def positive_check(square_radius,m,stub,base):
    (_,Y,Z,sy,sz,K,L),(_,x,y)=m,stub
    assert Y[0]<y[0]<=y[1]<Y[1]
    rad=base+slope*(K+x)
    k=minus((rad*rad,rad*rad),square(plus(y,(L,L))))
    assert rad>0 and k[0]>0
    zz=root(k)
    if sz<0:zz=(-zz[1],-zz[0])
    assert Z[0]<zz[0]<=zz[1]<Z[1]


low,high=[x*x for x in R[0]]
tests=[('squared radius of both stored FIN centres',q2[0])]
tests.extend((f'archive squared-radius midpoint numerator {i}/8',
              low+Q(i,8)*(high-low)) for i in range(1,8))
joint_witness=None
latent_state=None
coverage=[]
for desc,rr in tests:
    assert low<rr<high
    pool=[[(i,p) for i in range(1,64) if (p:=exact_cone_radius_box(rr,m,i))] for m in model]
    coverage.append([desc,*map(len,pool)])
    for i,u in pool[0]:
        for j,v in pool[1]:
            merged=clip(u[0],v[0])
            z=clip(merged,R[1]) if merged else None
            if z and z[0]<z[1]:
                base=sum(z)/2
                assert R[1][0]<base<R[1][1]
                positive_check(rr,model[0],u,base)
                positive_check(rr,model[1],v,base)
                joint_witness=dict(radiusVariant=desc,transverseCellNumerators=[i,j],
                                   transverseCellDenominator=64,strictSharedSourceRadiusCells=True,
                                   bothStrictPointCells=True)
                latent_state=(rr,base,u,v)
                break
        if joint_witness:break
    if joint_witness:break


def do_clip(n,X,m):
    _,Y,Z,sy,sz,K,L=m
    sx=polarity(X)
    x2=minus(n,square(Y))
    if x2[1]<0:return None
    if sx and x2[0]>0:
        X=clip(X,signed_root(x2,sx))
        if X is None:return None
    d=minus(n,square(X))
    if d[1]<=0:return None
    y=signed_root((max(d[0],0),d[1]),sy)
    Y=clip(y,Y)
    if Y is None:return None
    sd=plus(square(plus(Y,(L,L))),square(Z))
    if sd[1]<=0:return None
    sd=(max(sd[0],0),sd[1])
    radius=minus(signed_root(sd,1),times((slope,slope),plus((K,K),X)))
    return X,Y,radius


def signed_root(a,sg):
    x=sqrt_rational(a[0])[0] if a[0] else Q(0)
    y=sqrt_rational(a[1])[1]
    return (x,y) if sg>0 else (-y,-x)


def candidate_at(rr,xx,m):
    _,Y,Z,sy,sz,K,L=m
    y=signed_root((rr-xx*xx,rr-xx*xx),sy) if rr>xx*xx else None
    if not y or not(Y[0]<y[0]<=y[1]<Y[1]):return None
    D=plus(y,(L,L))
    z0,z1=sorted(Z,key=abs)
    al=plus(square(D),(z0*z0,z0*z0))
    ah=plus(square(D),(z1*z1,z1*z1))
    ci=slope*(K+xx)
    lo,hi=signed_root(al,1)[1]-ci,signed_root(ah,1)[0]-ci
    return [(lo,hi),xx,y] if lo<hi else None


X0,X1=[q[0] for q in model]
initial_n=clip(clip((low,high),plus(square(model[0][0]),square(model[0][1]))),
               plus(square(model[1][0]),square(model[1][1])))
assert initial_n
todo=[((initial_n,X0,X1),0,'')]
visited=0
status='shared-cell undecided'
classes={}
while todo and not joint_witness and visited<8191:
    (rr,x,y),d,trace=todo.pop()
    visited+=1
    a0,b0=do_clip(rr,x,model[0]),do_clip(rr,y,model[1])
    if a0 is None or b0 is None:
        label='cylinder box eliminated'
    elif (cand:=clip(a0[2],b0[2])) is None or clip(cand,R[1]) is None:
        label='shared cone radius eliminated'
    else:
        label=None
        n=(rr[0]+rr[1])/2
        if low<n<high:
            q0,q1=do_clip((n,n),a0[0],model[0]),do_clip((n,n),b0[0],model[1])
            if q0 and q1:
                mods=[]
                for Z,Q0,J in zip((x,y),(q0,q1),model,strict=True):
                    I=Q0[0]
                    width=I[1]-I[0]
                    mods.append([u for k in (1,2,3) if Z[0]<(xx:=I[0]+Q(k,4)*width)<Z[1]
                                 and (u:=candidate_at(n,xx,J)) is not None])
                for a1 in mods[0]:
                    for b1 in mods[1]:
                        p0=clip(a1[0],b1[0])
                        p1=clip(R[1],p0) if p0 else None
                        if p1 and p1[0]<p1[1]:
                            q=sum(p1)/2
                            positive_check(n,model[0],a1,q)
                            positive_check(n,model[1],b1,q)
                            joint_witness=dict(radiusVariant='adaptive shared radius search',
                                subdivisionPath=trace,strictSharedSourceRadiusCells=True,bothStrictPointCells=True)
                            latent_state=(n,q,a1,b1)
                            break
                    if joint_witness:break
        if not joint_witness:
            if d>=30:label='depth withheld'
            else:
                g=[rr,a0[0],b0[0]]
                j=d%3
                p=g[j];m=sum(p)/2
                for k,w in enumerate(((p[0],m),(m,p[1]))):
                    h=g.copy();h[j]=w
                    todo.append((tuple(h),d+1,trace+str(k)))
    if label:classes[label]=classes.get(label,0)+1
if joint_witness:status='strict joint witness'
elif not todo and not classes.get('depth withheld'):status='complete outer exclusion'

assert latent_state is not None and joint_witness
nr,br,u,v=latent_state
rc=root((nr,nr))
K,L=model[0][-2:]
assert model[1][-2:]==(K,L)
root0=br+slope*K
lambda0=times((slope,slope),rc)
assert root0>max(map(abs,lambda0))
def fact(sg):
    J=root0-sg*L
    return [plus((J,J), lambda0),times((2*sg,2*sg),rc),minus((J,J), lambda0)]
fs=[fact(z) for z in (1,-1)]
coeff_signs=[[polarity(v) for v in j] for j in fs]
f0,f1=fs
def positive_poly(coeff):
    x,y,z=coeff
    assert polarity(x)==polarity(z)==1
    return y[0]>=0 or minus(square(y),times((4,4),times(x,z)))[1]<0
if coeff_signs[0][0]==1 and coeff_signs[0][2]==-1 and positive_poly(f1):
    structural='positive to negative; second strict positive'
elif coeff_signs[1][0]==1 and coeff_signs[1][2]==-1 and positive_poly(f0):
    f0,f1=f1,f0
    structural='positive to negative; first strict positive'
else:
    structural='undecided by coefficient signs'
param=[]
for X,M in zip((u,v),model,strict=True):
    x,y=X[1:]
    d=plus(rc,(x,x))
    assert d[0]>0
    t=div(minus((Q(0),Q(0)),y),d)
    assert t[0]>0
    param.append(t)

def evf(P,t):
    return plus(P[0],plus(times(P[1],t),times(P[2],square(t))))
pr=max(v[1] for v in param)
continuous=(structural!='undecided by coefficient signs' and polarity(evf(f0,(pr,pr)))==1
            and [q[4] for q in model]==[-1,1])
if continuous:
    lo,hi=pr,pr+1
    while polarity(evf(f0,(hi,hi)))!=-1:
        hi*=2
    assert lo>0
    assert positive_poly(f1)
else:lo=hi=None
arc=dict(bothFiniteEndpointsInPointCells=True,uniquePositiveHalfCircleJoin=continuous,
         bothEndParametersBelowTheJoin=continuous,oppositeAxialSigns=[q[4] for q in model],
         coefficientSigns=coeff_signs,
         joinBracketDigest=None if lo is None else sha256(json.dumps([str(lo),str(hi)],separators=(',',':')).encode()).hexdigest())
print(json.dumps(dict(h=r['h'],edge=a['edge'],rows=rows,jointCellOverlap=co[0],jointLiteralOverlap=co[1],
     sharedLiteralCylinderRadiusSquared=True,commonCylinderRadiusRoundsToArchive=True,
     sameConeRadiusWithLiteralTransverseBits=verdict,witnessAxialBranches=sign_points,
     testedCommonCircleRadiusCandidates=coverage,strictSharedCarrierWitness=joint_witness,
     sharedSearch=dict(visited=visited,kept=len(todo),reasons=classes,status=status),latentSimpleFiniteArc=arc),
     sort_keys=True,separators=(',',':')))
