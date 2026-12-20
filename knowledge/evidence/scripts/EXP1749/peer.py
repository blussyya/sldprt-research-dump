"""Test the exact unrounded spline points against their literal peer planes."""
from pathlib import Path
import json
import sys

text=Path(sys.argv[1]).read_text()
pre,split,_=text.partition('\nprior=')
assert split
namespace={}
exec(compile(pre,sys.argv[1],'exec'),namespace)
Q=namespace['Q']
num=namespace['num']
out=[]
for j in json.load(sys.stdin):
    error,s=namespace['make_shape'](j['shape'])
    assert not error
    u,v=map(lambda x:num(bytes.fromhex(x)),j['uv'])
    point=namespace['evaluate'](s,u,v)
    assert point==namespace['direct_homogeneous'](s,u,v)
    assert point==namespace['evaluate'](s,u,v,alternate=True)
    raw=[bytes.fromhex(x) for x in j['xyz']]
    assert point!=tuple(map(num,raw))
    assert namespace['rounded'](point,raw)
    assert all(namespace['rounding_cell'](x,b) for x,b in zip(point,raw))
    o,n=([num(bytes.fromhex(x)) for x in j[k]] for k in ['origin','normal'])
    assert any(n)
    r=sum((p-a)*b for p,a,b in zip(point,o,n))
    sign=(r>0)-(r<0)
    if r:
        a=abs(r)
        p=a.numerator.bit_length()-a.denominator.bit_length()
        p-=a<Q(2)**p
        assert Q(2)**p<=a<Q(2)**(p+1)
        band=[p,p+1]
    else:band=None
    def exact_words(w):
        return w is not None and tuple(num(bytes.fromhex(x)) for x in w)==point
    endpoints=[i for i,v in enumerate(j['fin']) if exact_words(v)]
    limits=[[i,k] for i,row in enumerate(j['limit']) for k,v in enumerate(row) if exact_words(v)]
    out.append({'sign':sign,'exactFINPointMatches':endpoints,'exactLimitPointMatches':limits,'unnormalizedDotPowerOfTwoBand':band,'roundedXYZBitsEqual':True,
                'unroundedXYZNotEqual':True})
print(json.dumps(out,separators=(',',':')))
