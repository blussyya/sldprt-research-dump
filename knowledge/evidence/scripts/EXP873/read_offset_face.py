"""Read the typed offset value and the earlier elliptical face envelope."""
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (837,790,195)]
from read_versioned_split_selections import inputs,candidates,features_tag
from verify_template_radii import read_parameter
from parameters import keyword

f,=[f for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])) if f['sha'].startswith('51065319')]
assert f['version']==10000
stream=f['streams'][8]; b=stream['data']
assert stream['type']=='Config-N-ResolvedFeatures'
roles=list(candidates(b,features_tag(b)))
assert (12928,12976,36,'Surface-Offset1') in roles
assert (19535,19583,38,'Body-Move/Copy2') in roles
source,start,after,size_at=14142,15768,17836,15763
name=b'moSingleFaceRef_w'
assert b[source:source+6+len(name)]==struct.pack('<3H',65535,1,len(name))+name
assert b[size_at+4]==0
assert struct.unpack_from('<I',b,size_at)==(after-start+1,)
assert struct.unpack_from('<I',b,start)==(after-start-4,)
assert b[start+4:start+20]==bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
at,value=read_parameter(b,18462-32,'D1')
assert (at,value)==(18462,0.0001)
assert b[19045:19053]==b[at:at+8]
kv=next(s for s in f['streams'] if s['type'].startswith('KeyWords'))
assert keyword(kv)[1]['D1@Surface-Offset1']=={'0.1'}
print(json.dumps(dict(file=f['sha'],version=f['version'],stream=8,owner=36,atom=103,source=source,
                      start=start,end=after,sizeAt=size_at,D1=at,offsetMetres=value,copy=19045)))
