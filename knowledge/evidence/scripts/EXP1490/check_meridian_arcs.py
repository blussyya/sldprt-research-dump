"""Continue torus meridian cuts on the original cylinder support."""
from fractions import Fraction as Fq
import json
import math
from pathlib import Path
import struct
import sys
from mpmath import iv

iv.dps=int(sys.argv[2])
F=lambda x:iv.mpf(x.numerator)/x.denominator
Q=lambda x:Fq(struct.unpack('<d',bytes.fromhex(x))[0])
V=lambda a:[F(Q(x))for x in a]
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
mul=lambda a,s:[x*s for x in a]
add=lambda a,b:[x+y for x,y in zip(a,b)]
sub=lambda a,b:[x-y for x,y in zip(a,b)]
cross=lambda a,b:[a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3]for j in range(3)]
norm=lambda a:iv.sqrt(sum(x**2 for x in a))
unit=lambda a:mul(a,1/norm(a))
J=lambda a,b:iv.mpf([a,b])
mid=lambda x:float(x.mid)
lo=lambda x:math.nextafter(float(x.a),-math.inf)
hi=lambda x:math.nextafter(float(x.b),math.inf)
sgn=lambda x:1 if x>0 else -1 if x<0 else 0
EPS=iv.mpf('1e-25')


def cut(o,chart_points):
    kind={a['type']:a for a in o['supports']}
    p,t=kind['CYLINDER'],kind['TORUS']
    rawA,rawB=[[Q(x)for x in z['a']]for z in (p,t)]
    if not any(cross(rawA,rawB)):
        return {'status':'exact parallel axis outside meridian scope'}
    A,B=unit(V(p['a'])),unit(V(t['a']))
    O,C=V(p['p']),V(t['p'])
    R,r,rc=[F(Q(x))for x in (t['R'],t['r'],p['r'])]
    if not R>r>0:return {'status':'not an ordinary ring torus'}
    P=[V(x)for x,_ in o['vertices']]
    if len(P)!=2:return {'status':'native vertex pair absent'}
    faceSense=(-1)**sum(k['sense']=='-'for k in o['supports'])
    edgeSense=faceSense*(1 if o['edgeSense']else -1)

    def chart(p):
        v=sub(p,C);z=dot(v,B);q=sub(v,mul(B,z));rho=norm(q)
        c=rho-R
        d=iv.sqrt(c**2+z**2)
        if not rho>EPS or not d>EPS:return None
        return mul(q,1/rho),[c/d,z/d]

    def orientation(p):
        u=chart(p)
        if u is None:return 0
        q,(c,s)=u
        a=cross(sub(p,O),A)
        nc=cross(A,a)
        nt=add(mul(q,c),mul(B,s))
        order={'CYLINDER':nc,'TORUS':nt}
        tangent=cross(*(order[k['type']]for k in o['supports']))
        d=add(mul(q,-s),mul(B,c))
        return dot(tangent,d)

    score=[orientation(p)for p in P]
    if any(isinstance(v,int)for v in score):return {'status':'meridian angle unavailable'}
    reversed=abs(mid(score[1]))>abs(mid(score[0]))
    if reversed:
        P.reverse();score.reverse();edgeSense=-edgeSense
    direction=sgn(score[0]*edgeSense)
    if direction==0:return {'status':'stored vertex meridian direction ambiguous'}
    X,(c0,s0)=chart(P[0]);Y=cross(B,X)
    X1,(c1,s1)=chart(P[1])
    delta=iv.atan2(s1*c0-c1*s0,c1*c0+s1*s0)
    if sgn(delta)==0:return {'status':'native meridian span ambiguous'}
    if sgn(delta)!=direction:delta+=direction*2*iv.pi
    if hi(abs(delta))<1e-12:return {'status':'near-zero meridian span'}

    def eval(phi,theta):
        cp,sp=iv.cos(phi),iv.sin(phi)
        co,si=c0*cp-s0*sp,s0*cp+c0*sp
        u,v=iv.cos(theta),iv.sin(theta)
        e=add(mul(X,u),mul(Y,v))
        ep=add(mul(X,-v),mul(Y,u))
        rho=R+r*co
        p=add(C,add(mul(e,rho),mul(B,r*si)))
        b=cross(sub(p,O),A)
        pt=mul(ep,rho)
        pp=add(mul(e,-r*si),mul(B,r*co))
        f=sum(x**2 for x in b)-rc**2
        return f,2*dot(b,cross(pt,A)),2*dot(b,cross(pp,A)),p

    def box(phi,theta0,theta1):
        _,j,_,_=eval(phi,J(theta0,theta1))
        d=sgn(j)
        if not d:return 0,None
        p=phi.mid;rad=abs(phi-p)
        ends=[]
        for t in (theta0,theta1):
            at=iv.mpf(t)
            f=eval(p,at)[0]
            derivative=eval(phi,at)[2]
            ends.append(sgn(f+J(-1,1)*abs(derivative)*rad))
        return (d,j)if ends==[-d,d]else (0,None)

    def refine(phi,l,r,d):
        l,r=iv.mpf(l),iv.mpf(r)
        for _ in range(95):
            if r-l<iv.mpf('1e-22'):return l,r
            x=(l+r)/2
            v=sgn(eval(phi,x)[0])
            if not v:return None
            if v==d:r=x
            else:l=x
        return None

    start=iv.mpf(0)
    for exp in range(-15,-3):
        w=10.0**exp
        d,_=box(start,-w,w)
        edge=refine(start,-w,w,d)if d else None
        if edge is not None:break
    else:return {'status':'no simple root near first native vertex'}
    initial=J(edge[0].a,edge[1].b)
    startErr=hi(norm(sub(eval(start,initial)[3],P[0])))
    x=Fq(0);used=[];probes=0
    while x<1:
        depth=max(0,5 if not used else used[-1][-2]-1)
        while depth<=23:
            probes+=1
            if probes>2000:return {'status':'root box budget','covered':[x.numerator,x.denominator],'boxes':len(used)}
            y=min(Fq(1),x+Fq(1,2**depth))
            t0,t1=F(x)*delta,F(y)*delta
            phi=J(min(t0.a,t1.a),max(t0.b,t1.b))
            z=mid((edge[0]+edge[1])/2)
            _,j,k,_=eval(t0,iv.mpf(z))
            if not sgn(j):depth+=1;continue
            step=max(1e-12,hi(abs(delta))*float(y-x)*max(1e-5,abs(mid(k/j))))
            for ratio in (.25,.5,1,2,4,8,16):
                l=min(z-step*ratio,lo(edge[0]));u=max(z+step*ratio,hi(edge[1]))
                d,j=box(phi,l,u)
                if not d:continue
                end=refine(t1,l,u,d)
                if end is None:continue
                used.append([x,y,l,u,d,depth,lo(abs(j))])
                x=y;edge=end;break
            else:depth+=1;continue
            break
        else:return {'status':'simple root chain stops','covered':[x.numerator,x.denominator],'boxes':len(used)}
    endErr=hi(norm(sub(eval(delta,J(edge[0].a,edge[1].b))[3],P[1])))
    inside=outside=refused=0
    errs=[]
    for rawp in chart_points[1:-1]:
        p=V(rawp)
        uv=chart(p)
        if not uv:refused+=1;continue
        _,(c,s)=uv
        phi=iv.atan2(s*c0-c*s0,c*c0+s*s0)
        if sgn(phi)==-direction:phi+=direction*2*iv.pi
        ratio=phi/delta
        if ratio<0 or ratio>1:outside+=1;continue
        box0=next((z for z in used if ratio>=F(z[0]) and ratio<=F(z[1])),None)
        if box0 is None:refused+=1;continue
        _,_,l,u,d,_,_=box0
        interval=refine(phi,l,u,d)
        if interval is None:refused+=1;continue
        inside+=1
        err=hi(norm(sub(eval(phi,J(interval[0].a,interval[1].b))[3],p)))
        errs.append(err)
    return {'status':'certified meridian graph','reversed':reversed,'boxes':len(used),
       'minDerivativeSquareMetresPerRadian':min(q[-1]for q in used),
       'meridianSpanRadiansUpper':hi(abs(delta)),
       'startVertexDistanceMetresUpper':startErr,'endVertexDistanceMetresUpper':endErr,
       'insideChart':inside,'outsideChart':outside,'chartWindowAmbiguous':refused,
       'maxChartMetresUpper':max(errs,default=None)}


if __name__=='__main__':
    for line in Path(sys.argv[1]).open():
        q=json.loads(line)
        if len(sys.argv)>3 and sys.argv[3]!='reverse' and q['h'][:8]!=sys.argv[3]:continue
        if len(sys.argv)>3 and sys.argv[3]=='reverse':q['stored']['edgeSense']=not q['stored']['edgeSense']
        s=cut(q['stored'],q['chart'])
        print(json.dumps({**{k:q[k]for k in ('h','edge','group','code')},**s},separators=(',',':')),flush=True)
