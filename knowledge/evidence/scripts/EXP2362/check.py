from math import isqrt
from pathlib import Path
import sys

S,E=map(Path,sys.argv[1:3])
p=E/'check.py'
txt=p.read_text()
exec(compile(txt[:txt.index('\naxes=')],str(p),'exec'),globals())

def sqrt_bounds(r):
    assert r>0
    B=1<<192
    t=isqrt((r.numerator*B*B)//r.denominator)
    a,b=Q(t,B),Q(t+1,B)
    assert a*a<=r<b*b
    return (a,a) if a*a==r else (a,b)

def con(vector,origin,raw,inner):
    x,y=cell(raw)
    a,b=sqrt_bounds(dot(vector,vector))
    assert a>0
    dot0=dot(vector,origin)
    l,h=((max(x*a,x*b),min(y*a,y*b)) if inner else
         (min(x*a,x*b),max(y*a,y*b)))
    return None if l>h else (vector,l+dot0,h+dot0)

def linear(constraint,origin,raw):
    l,h=cell(raw)
    x=dot(constraint,origin)
    return constraint,l+x,h+x

prior={tuple(r['key']):r for r in json.loads((E/'proof.json').read_bytes())}
basis=[tuple(Q(i==j)for i in range(3)) for j in range(3)]
out=[]
for f in json.load(sys.stdin):
 for r in f['list']:
    for j in range(len(bits(r['xyz']))//3):
        k=(f['h'],f['stream'],f['frame'],r['curve'],j)
        if k not in want:continue
        want.remove(k);old=prior.pop(k)
        xyz=bits(r['xyz'])[j*3:j*3+3];uv=bits(r['uv'])[j*4:j*4+4]
        P,N,U=[vals(r['plane'][f]) for f in ('O','N','U')]
        O,A=[vals(r['cone'][f]) for f in ('O','A')]
        R,=vals(r['cone']['R']); sine,=vals(r['cone']['sin']);cosine,=vals(r['cone']['cos'])
        assert dot(A,A)==1 and dot(N,N) and cosine>0 and sine
        t=sine/cosine
        V=cross(N,U); W=sub(U,mul(N,dot(N,U)/dot(N,N)))
        assert dot(W,N)==0 and dot(V,N)==0 and dot(W,V)==0
        assert dot(U,U)>0 and dot(V,V)>0 and dot(W,W)>0
        I=[(v,*cell(x)) for v,x in zip(basis,xyz)]
        base=[linear(U,P,uv[0]),linear(V,P,uv[1])]
        assert assess(P,N,I+base,O,A,R,t)==old['tests']['plane ordered pair']
        assert all(dot(sub(x,P),N)==0 and dot(x,U)-dot(P,U)==dot(x,W)-dot(P,W)
                   for x in clip(P,N,I))
        row={}
        for key,x in [('normalized raw projections',U),('normalized in-plane projections',W)]:
            for variant,extra,index in [('ordered',[],(0,1)),
                                        ('swapped',[],(1,0)),
                                        ('ordered plus axial 3',[linear(A,O,uv[3])],(0,1))]:
                q=[con(x,P,uv[index[0]],False),con(V,P,uv[index[1]],False)]
                assert all(z is not None for z in q)
                outer=assess(P,N,I+q+extra,O,A,R,t)
                z=[con(x,P,uv[index[0]],True),con(V,P,uv[index[1]],True)]
                inner=None if any(w is None for w in z) else assess(P,N,I+z+extra,O,A,R,t)
                if inner and inner['verdict']=='strict joint bracket':
                    assert outer['verdict']=='strict joint bracket'
                row[key+' '+variant]=dict(outer=outer,inner=inner)
        out.append(dict(key=k,tests=row))
assert not want and not prior and len(out)==8
print(json.dumps(sorted(out,key=lambda r:r['key']),sort_keys=True,separators=(',',':')))
