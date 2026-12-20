"""Check the new sparse index against every EXP1760 input range."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import lzma
from pathlib import Path
import sys

newproof, delta, *previous_args=sys.argv[1:]
assert len(previous_args)==25
root=Path(previous_args[0])
proof=json.loads(lzma.decompress(Path(newproof).read_bytes()))
payload=Path(delta).read_bytes()
assert sha256(payload).hexdigest()==proof['deltaSHA256']
addition='''
previous_Index=union.Index
class DependencyIndex:
    def __new__(cls,name,p,offsets,base):
        if name!='spCurveDependencies':
            return previous_Index(name,p,offsets,base)
        obj=super().__new__(cls)
        obj.name=name
        obj.spans={}
        short={(h[:8],i,j):(h,i,j) for h,i,j in base}
        assert len(short)==len(base)==289
        claimed={key_for(row):row for row in newproof['frames']}
        def verify(k,v):
            old=claimed[k];d=base[k]
            assert all(old[x]==d[x] for x in ('expandedDigest','streamDigest'))
            assert sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()==old['roleDigest']
            assert len(v)==old['spans'] and union.checks(v,d['bytes'])==old['bytes']
        for h,i,j,v in json.loads(payload):
            k=short[h,i,j]
            assert k not in obj.spans and all(row[-2:]==[1762,'plain'] for row in v)
            verify(k,v);obj.spans[k]=v
        for k in base:
            if k not in obj.spans:verify(k,[])
        assert len(obj.spans)==newproof['framesChanged']
        return obj
    def frame(self,k):
        return self.spans.get(k,[])
union.Index=DependencyIndex
opts.extend(('--index','spCurveDependencies','EXP1762','local redacted ranges'))
'''
p=root/'EXP1760/extend.py'
s=p.read_text()
anchor="p=root/'EXP1696/project_residual.py'"
assert s.count(anchor)==1
sys.argv=[str(p),*previous_args]
out=io.StringIO()
with redirect_stdout(out):
    exec(compile(s.replace(anchor,addition+anchor),str(p),'exec'),
         {'newproof':proof,'payload':payload,'key_for':lambda r:(r['h'],r['stream'],r['frame'])})
now=json.loads(out.getvalue())
before=json.loads((root/'EXP1760/residual-proof.json').read_bytes())
n=now['covered'].pop('spCurveDependencies')
assert now['covered']==before['covered'] and n==proof['bytes'] and before['remaining']-n==now['remaining']
assert all('SP_CURVE.'+f+'|p' not in now['remainingByDeclaredField'] for f in ['surface','b_curve','original'])
print(json.dumps({'priorRemaining':before['remaining'],'newBytes':n,'remaining':now['remaining'],
                  'frames':now['frameCount'],'orderedFrameSHA256':now['orderedFrameSHA256']},
                 sort_keys=True,separators=(',',':')))
