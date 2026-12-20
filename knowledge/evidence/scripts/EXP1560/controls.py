"""Check annotation coefficients without emitting the earlier ray coordinates."""
import base64
import json
import lzma
import math
from pathlib import Path
import struct
import sys

S,proof=map(Path,sys.argv[1:3])
mode=sys.argv[3]
F={(q['file'],q['stream'],q['start']):q
   for q in json.load(lzma.open(S/('EXP1208/'+mode+'-angular-rays.json.xz')))['rows']}
Q={}
for q in json.loads(proof.read_text())['rows']:
    Q.setdefault((q['file'],q['stream']),[]).append(q)
R=[]
for line in sys.stdin:
    h,i,c,rb,_=json.loads(line)
    key=(h,i)
    if key not in Q:continue
    b=base64.b64decode(rb)
    for q in Q.pop(key):
        f=F[h,i,q['earlier']]
        start=q['start'];p=q['at'];r=q['earlier']
        O=q['test']
        direction='direct' if O['normal']<=1e-9 else 'reversed' if O['opposite']<=1e-9 else 'other'
        u,v=[struct.unpack_from('<3d',b,a)for a in (p,p+24)]
        xyz=lambda o:struct.unpack_from('<3d',b,o)
        C=xyz(r+80);P1=xyz(r+56);P2=xyz(r+104);X=xyz(r+152)
        coords=[struct.unpack_from('<2d',b,p+d)for d in (48,64)]
        midpoint=[tuple(c+(e-c)/2 for c,e in zip(C,P))for P in (P1,P2)]
        midErrs=[math.dist(M,X)for M in midpoint]
        shiftedMid=[max(math.dist(xyz(r+152+d),M)for M in midpoint)for d in (-4,-2,2,4)]
        rays=[tuple(x-y for x,y in zip(P,C))for P in (P1,P2)]
        def radial(j):
            return max(math.dist(t,tuple(k*x+0*m*w for x,w in zip(u0,(-u0[1],u0[0],0))))
                for t,u0,(k,m)in zip(rays,(u,v),[x if j==0 else x[::-1] for x in coords]))
        x,y=radial(0),radial(1)
        full=abs(struct.unpack_from('<d',b,r+298)[0]-2*math.pi)<1e-9
        modeFlag=struct.unpack_from('<H',b,p-5)[0]
        controlled=x if not full and modeFlag==0 else y if modeFlag==1 or full else None
        shifted=[]
        for d in (-4,-2,2,4):
            values=[struct.unpack_from('<2d',b,p+x+d)for x in (48,64)]
            z=[q[0]if not full and modeFlag==0 else q[1]for q in values]
            shifted.append(max(math.dist(t,tuple(a*k for a in u0))for t,u0,k in zip(rays,(u,v),z))
                           if all(math.isfinite(k)for k in z)else None)
        w=dict(modeFlag=modeFlag,controlChoice=controlled,shiftedRadial=shifted,midErrs=midErrs,shiftedMid=shiftedMid,
            tailDistanceCentre=math.dist(X,C),displacedMidpoint=math.dist(X,C)>1e-9,
            midpointFingerprint=coords==[(-.0005,.0005),(-.0005,.0005)],
            midpointRayError=max(math.dist(tuple(2*(x-y)for x,y in zip(X,C)),r0)for r0 in rays),
            midpointRayBits=all(struct.pack('<3d',*(2*(x-y)for x,y in zip(X,C)))==struct.pack('<3d',*r0)for r0 in rays),
            midpointBits=[struct.pack('<3d',*M)==b[r+152:r+176]for M in midpoint],xRadial=[0,x],yRadial=[0,y])
        R.append(dict(h=h,i=i,c=c,start=start,at=p,earlier=r,result=direction,mode=f['mode'],
                      fullTurn=f['fullTurn'],ruleWitness=w))
assert not Q
print(json.dumps(sorted(R,key=lambda z:(z['h'],z['i'],z['start'])),separators=(',',':')))
