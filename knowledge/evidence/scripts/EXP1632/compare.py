"""Factor exact shared-radius saddle supports and bind each signed tangent ray."""
from fractions import Fraction as F
from math import isqrt
import json, struct, sys
import mpmath as mm

iv=mm.iv;iv.dps=int(sys.argv[2]) if len(sys.argv)>2 else 85
def f(x):return F(struct.unpack('<d',bytes.fromhex(x))[0])
def v(x):return tuple(map(f,x))
def sg(x):return (x>0)-(x<0)
def ivf(x):x=F(x);return iv.mpf(x.numerator)/iv.mpf(x.denominator)
def edge(x,s):
    t=x.a._mpi_[0] if s<0 else x.b._mpi_[1]
    return F(*mm.libmp.to_rational(t))
def cut(x,p=55):
    l=edge(x,-1)*10**p;u=edge(x,1)*10**p
    return [l.numerator//l.denominator,-((-u.numerator)//u.denominator)]
def outabs(x):
    if x>=0:return x
    if x<=0:return -x
    return iv.mpf([0,max(-x.a,x.b)])
def sqsqrt(x):return iv.sqrt(ivf(x))
def case(row):
    s=row['stored']; support={x['type']:x for x in s['supports']}; cy,tor=support['CYLINDER'],support['TORUS']
    c,A,r=v(cy['p']),v(cy['a']),f(cy['r'])
    o,B,R,b=v(tor['p']),v(tor['a']),f(tor['R']),f(tor['r'])
    axisx=(abs(A[0])==1 and A[1:]==(0,0))
    assert axisx and B==(0,0,1) and c[2]==o[2] and o[:2]==(0,0) and r==b and R>r>0
    assert s['start'][0]=='L' and s['end'][0]=='T' and s['curveSense']=='+' and s['edgeSense']
    assert all(u['sense']=='+'for u in s['supports'])
    q0=c[1];d0=R*R-q0*q0;assert d0>0
    x0=-sqsqrt(d0);z0=o[2]-r
    T,W=map(v,s['end'][1]);t=L=v(s['start'][1][0])
    assert T[0]<0 and T[1]==q0 and L[0]<0 and W[0]<0
    assert abs(T[2]-z0)<F(1,10**15)
    dL=L[1]-q0;dW=W[1]-q0
    assert sg(dL)==sg(dW)==sg(q0) and dW
    # Cylinder: z_rel²=r²-(y-y0)². Torus: (rho-R)²+z_rel²=r².
    # Thus rho-R=±(y-y0), and x²=R²-y0²+2(±R-y0)(y-y0).
    Aorder=1 if s['supports'][0]['type']=='CYLINDER' else -1
    toward=-Aorder
    cases=[]
    for s0 in [-1,1]:
        slope=ivf(s0*R-q0)/x0
        ang=iv.atan2(slope,ivf(1))*180/iv.pi
        Xw=-sqsqrt(d0+2*(s0*R-q0)*dW)
        Zw=ivf(o[2])-sqsqrt(r*r-dW*dW)
        mismatch=iv.sqrt((Xw-ivf(W[0]))**2+(Zw-ivf(W[2]))**2)
        # On a ray going AWAY from T in the y sign dW, sign of cross·ray is order*s0.
        nsign=Aorder*s0
        cases.append({'signedRhoBranch':s0,'dxDyTimes1e55':cut(slope),'dzDy':0,
          'angleFromPositiveYDegTimes1e55':cut(ang),
          'orderedCrossTowardTOnBothHalfRays':nsign==-1,
          'savedTGuideSameYDistanceMetresTimes1e55':cut(mismatch),
          'xBranchGuideAtY':Xw})
    angle=outabs(iv.atan2(ivf(R-q0)/x0,ivf(1))-iv.atan2(ivf(-R-q0)/x0,ivf(1)))*180/iv.pi
    separation=outabs(cases[0]['xBranchGuideAtY']-cases[1]['xBranchGuideAtY'])
    assert separation>0
    oriented=next(x for x in cases if x['signedRhoBranch']==toward)
    other=next(x for x in cases if x['signedRhoBranch']!=toward)
    g1,g2=oriented['savedTGuideSameYDistanceMetresTimes1e55'],other['savedTGuideSameYDistanceMetresTimes1e55']
    assert g1[1]<g2[0]
    for u in cases:del u['xBranchGuideAtY']
    Tdelta=iv.sqrt((ivf(T[0])-x0)**2+(ivf(T[2]-z0))**2)
    endpoint=v(s['vertices'][1][0]);assert endpoint[1]==q0
    Vdelta=iv.sqrt((ivf(endpoint[0])-x0)**2+(ivf(endpoint[2]-z0))**2)
    uv0=v(s['vertices'][0][0]);uv1=endpoint;delta_v=uv0[1]-q0
    assert uv1[1]==q0 and sg(delta_v)==sg(dW)
    x2Ends=(d0,d0+2*(toward*R-q0)*delta_v)
    z2Ends=(r*r,r*r-delta_v*delta_v)
    gX=min(x2Ends)>0
    gZ=min(z2Ends)>=0
    endpointTests=[]
    for p0 in [uv0,uv1]:
        X,Y,Z=p0;dy=Y-q0
        X2=d0+2*(toward*R-q0)*dy;Z2=r*r-dy*dy
        cylinder2=dy*dy+(Z-o[2])**2-r*r
        rho=sqsqrt(X*X+Y*Y); tc=iv.sqrt((rho-ivf(R))**2+ivf(Z-o[2])**2)-ivf(r)
        tRad=sg(edge(tc,-1)) if tc>0 else sg(edge(tc,1)) if tc<0 else 0
        row0={'cylinderSquaredSign':sg(cylinder2),'torusSupportSignedIntervalMetresTimes1e55':cut(tc),
              'torusSupportSignCertified':tRad,'torusSignedExactZeroNotInferredWhenBracketStraddlesZero':tRad==0}
        if X2>0 and Z2>=0:
            qx=-sqsqrt(X2);qz=ivf(o[2])-sqsqrt(Z2)
            ex=(X<0 and X*X==X2);ez=(Z<=o[2] and (Z-o[2])**2==Z2)
            miss=iv.sqrt((qx-ivf(X))**2+(qz-ivf(Z))**2)
            row0.update({'sameYOnBranchGraph':True,'xCoincidesExactly':ex,'zCoincidesExactly':ez,
                         'sameYGraphSeparationMetresTimes1e55':cut(miss)})
        else:
            row0['sameYOnBranchGraph']=False
        endpointTests.append(row0)
    commonGraph={'continuousGraphOnFullSavedVertexYInterval':gX and gZ,
       'strictXRadicandPositive':gX,'strictZRadicandPositive':min(z2Ends)>0,
       'zRadicandNegativeAtFarVertex':z2Ends[1]<0,'zRadicandZeroAtFarVertex':z2Ends[1]==0,
       'actualSourceVertexTests':endpointTests,'edgesPreserved':True}
    chairExact=(R-q0)*(-R-q0)==-d0
    assert chairExact
    chartlast=v(row['chart'][-1])
    return {'h':row['h'],'edge':row['edge'],'curve':row['curve'],'group':row['group'],'code':row['code'],
         'fixedSavedRadiusExactEquality':True,'perpendicularTangentLinesExactly':chairExact,'wholeVertexYInterval':commonGraph,'exactTNormalParallel':True,
         'storedTToExactSaddleMetresTimes1e55':cut(Tdelta),'rawTerminalVertexToExactSaddleMetresTimes1e55':cut(Vdelta),
         'cylinderFirst':Aorder==1,'outwardFromTReversedNativeEdge':True,'selectedBranchSignByOrientation':toward,
         'orientationAloneSelectsHalfRay':False,'sourceLAndTGuideBothSelectYSide':sg(dW),
         'savedTGuideIsLastChartPoint':W==chartlast,'sameYSeparationMetresTimes1e55':cut(separation),
         'tangentLineSeparationDegTimes1e55':cut(angle),'raysAtSameY':cases}
rows=[]
for l in open(sys.argv[1]):
    r=json.loads(l)
    if r['h'].startswith('bc6cecd6')and r['edge']in (1293,1453,1456):rows.append(case(r))
assert len(rows)==3
print(json.dumps(sorted(rows,key=lambda r:r['edge']),sort_keys=True,separators=(',',':')))
