"""EXP-853. Read the saved start-angle points and recover their plane frame."""
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import inputs

CASES={'d799e9a3':(7,10000,68891),'0d68d32d':(9,15000,51474)}


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))


def unit(a):
    n=math.hypot(*a)
    assert n>0
    return tuple(x/n for x in a)


def read(f):
    d=f['sha'][:8];i,c,t=CASES[d]
    assert c==f['version']
    b=f['streams'][i]['data']
    assert b[t-30:t-22]==b'\xff\xfe\xff\x02D\x007\x00'
    theta,=struct.unpack_from('<d',b,t)
    a=t+31
    first,start,centre=[struct.unpack_from('<3d',b,p) for p in (a,a+24,a+48)]
    u=sub(first,centre);r=math.hypot(*u)
    assert abs(math.dist(start,centre)-r)<2e-17
    fields=[[d,i,a,a+24,'helixStart.zeroAnglePoint'],[d,i,a+24,a+48,'helixStart.rotatedStartPoint'],
            [d,i,a+48,a+72,'helixStart.circleCentre']]
    if c==15000:
        m,T=t+108,t+180
        R=struct.unpack_from('<9d',b,m)
        inverse=struct.unpack_from('<3d',b,T)
        assert R[0]==1 and R[5]==-1 and R[7]==1
        assert b[m-1]==1 and b[m:m+96]==b[40021:40117]
        assert R==struct.unpack_from('<9d',b,39448)
        assert inverse==struct.unpack_from('<3d',b,39520)
        normal=unit(R[2::3])
        O=tuple(-dot(R[3*j:3*j+3],inverse) for j in range(3))
        assert abs(dot(normal,sub(start,O)))<1e-17
        assert abs(dot(normal,sub(centre,O)))<1e-17
        assert theta==0 and b[a:a+24]==b[a+24:a+48]
        fields.extend([[d,i,m,m+72,'helixStart.sourcePlaneRotation'],
                       [d,i,T,T+24,'helixStart.sourcePlaneInverseTranslation']])
    else:
        assert abs(theta-math.pi/2)<1e-12
        normal=unit(cross(u,sub(start,centre)))
        assert math.dist(normal,(0,0,1))<1e-14
    v=cross(normal,u)
    predicted=tuple(p+math.cos(theta)*x+math.sin(theta)*y for p,x,y in zip(centre,u,v))
    error=math.dist(start,predicted)
    assert error<1e-17
    if theta:
        wrong=tuple(p+math.cos(theta)*x-math.sin(theta)*y for p,x,y in zip(centre,u,v))
        assert math.dist(start,wrong)>.002
    return dict(file=f['sha'],stream=i,save=c,offset=t,angle=theta,radius=r,rotateError=error,
                fields=fields,start=start,centre=centre,axis=tuple(-x for x in normal))


def main():
    root,maps=map(Path,sys.argv[1:3])
    R=[read(f) for f in inputs(root,maps) if f['sha'][:8] in CASES]
    assert len(R)==2
    if len(sys.argv)==3:
        for q in R:
            for k in ('start','centre','axis'):
                del q[k]
    else:
        assert sys.argv[3]=='--native'
    print(json.dumps(sorted(R,key=lambda q:q['file']),separators=(',',':'),sort_keys=True))


if __name__=='__main__':
    main()
