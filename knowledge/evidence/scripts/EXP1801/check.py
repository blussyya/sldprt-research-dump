from fractions import Fraction as Q
import json,lzma,struct,sys
def dec(s):
    return tuple(map(Q,struct.unpack('>'+'d'*(len(s)//16),bytes.fromhex(s))))
def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))
def dot(a,b):
    return sum(x*y for x,y in zip(a,b))
def cross(a,b):
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def sign(x):
    return (x>0)-(x<0)
with lzma.open(sys.argv[1]) as f:
    old=json.load(f)
out=[]
for a,b in zip(json.load(sys.stdin),old,strict=True):
    cases=a.pop('support')
    assert a==b
    for edge,fin,trim,host,kind,fields,raw,points in cases:
        q={k:dec(v) for k,v in zip(fields,raw,strict=True)}
        result=[]
        for w in map(dec,points):
            d=diff(w,q['pvec']); A=q.get('normal',q.get('axis'))
            X=q['x_axis']; unit=dot(A,A)==dot(X,X)==1 and dot(A,X)==0
            if kind=='PLANE':
                assert any(A)
                x=dot(A,d)
                result.append(['literalPlane',sign(x)])
            else:
                assert kind=='CYLINDER'
                R,=q['radius'];assert R>0
                if not unit:
                    result.append(['nonUnitFrameRefusal',None]);continue
                x=dot(d,d)-dot(A,d)**2-R**2
                assert x==dot(cross(A,d),cross(A,d))-R**2
                result.append(['unitCylinder',sign(x)])
        out.append([a['h'],a['code'],a['config'],a['expandedDigest'],edge,fin,trim,host,kind,result])
assert len(out)==7
print(json.dumps(out,separators=(',',':')))
