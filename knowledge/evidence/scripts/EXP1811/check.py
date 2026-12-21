from collections import Counter
from fractions import Fraction as Q
import json,lzma,struct,sys
def d(s):return tuple(map(Q,struct.unpack('>3d',bytes.fromhex(s))))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sign(x):return (x>0)-(x<0)
def simple(P):
    if len(P)==3:return True
    mul=lambda a,b,c:sign((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    for i in range(2):
        a,b,c,e=(P[(i+j)%4] for j in range(4))
        x,y,z,w=mul(a,b,c),mul(a,b,e),mul(c,e,a),mul(c,e,b)
        if not all((x,y,z,w)) or x!=y and z!=w:return False
    return True
prior={(r[0],r[1],r[2]):(r[3],r[4]//5) for r in json.load(lzma.open(sys.argv[1]))['frames']}
C=Counter(); rows=[]
for a in json.load(sys.stdin):
    key=(a['h'],a['stream'],a['frame'])
    assert prior.pop(key)==(a['expandedDigest'],len(a['data']))
    C.update(a['counts'])
    for n,ns,X in a['data']:
        C['raw sense '+ns[1]]+=1
        geom=None
        if X:
            f,fs,l,o,A,L=X
            origin,normal=d(o),d(A)
            P=[d(r[7]) for r in L]
            if len(set(P))!=len(P) or not any(normal) or any(dot(normal,sub(x,origin)) for x in P):
                C['planeOrDistinctRefusal']+=1
            elif any(not any(d(r[9])) or any(any(cross(sub(x,d(r[8])),d(r[9]))) for x in [P[j-1],P[j]]) for j,r in enumerate(L)):
                C['literalLineRefusal']+=1
            else:
                k=next(i for i,x in enumerate(normal) if x)
                U=[(x[(k+1)%3],x[(k+2)%3]) for x in P]
                area=sign(normal[k]*sum(x[0]*y[1]-x[1]*y[0] for x,y in zip(U,U[1:]+U[:1])))
                xyz=sign(sum(dot(normal,cross(x,y)) for x,y in zip(P,P[1:]+P[:1])))
                assert area==xyz
                if not area or not simple(U):C['simpleOrAreaRefusal']+=1
                else:
                    face,plane=map({'+':1,'-':-1}.get,[fs[1],ns[1]])
                    assert face is not None and plane is not None
                    for k,h in [('face',face),('plane',plane),('product',face*plane)]:
                        C[k+(' agrees' if area==h else ' disagrees')]+=1
                    C['admitted']+=1
                    geom=[f,fs,l,area,[r[:7] for r in L]]
        rows.append([*key,a['expandedDigest'],a['code'],n,ns,geom])
assert not prior and len(rows)==6850
print(json.dumps(dict(counts=dict(sorted(C.items())),rows=rows),separators=(',',':')))
