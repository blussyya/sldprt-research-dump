"""Read the two choices and their result keys before the mixed body list."""
from pathlib import Path
import json,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (837,790)]
from read_versioned_split_selections import inputs,candidates,features_tag
from verify_template_radii import read_parameter

part,=[f for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])) if f['sha'].startswith('7e45bc30')]
assert part['version']==13000
b=part['streams'][9]['data']
assert (122625,122659,137,'Chamfer1') in list(candidates(b,features_tag(b)))
S=bytes.fromhex('7dc39425ad49b254')*2
E=bytes.fromhex('de8101000000000000000400000000020000')
assert b[122980:122982]==b'\x02\x00'
assert b[123278:123282]==bytes.fromhex('91800200')
assert b[123720:123724]==bytes.fromhex('91800000')
assert b[123282+11:123282+19]==b[123572+11:123572+19]==struct.pack('<2I',105,105)
assert b[123282+84:123282+86]==E[:2] and b[123388:123404]==S
assert struct.unpack_from('<H',b,123572+84)==(2376,)
ws=[]
for key,start,z,result in [(1,122982,123126,122948),(2,123126,123278,122968)]:
 assert b[start:start+18]==E and b[start+22:start+38]==S
 assert struct.unpack_from('<3I',b,result)==(137,0x62159df9,key)
 names=[]
 for p in range(start+38,z-19):
  tag,zero,fr,doc,owner,stamp,k=struct.unpack_from('<4H3I',b,p)
  if tag>=0x8000 and (zero,fr,doc)==(0,0x8037,58):
   assert 0x30000000<stamp<0x70000000 and 0<=k<16
   names.append([p,tag,owner,stamp,k])
 assert len(names)==4
 ws.append(dict(key=key,offset=start,resultNameOffset=result,names=names))
for i,(p,*_) in enumerate(ws[0]['names']):
 j=123406+(p-123022)
 assert b[p:p+20]==b[j:j+20] and b[j:j+20]!=b[j+2:j+22]
p,D1=read_parameter(b,124279-32,'D1'); q,D2=read_parameter(b,125873-32,'D2')
assert p==124279 and q==125873
print(json.dumps(dict(file=part['sha'],version=13000,stream=9,owner=137,stamp=0x62159df9,atom=105,
                      nestedRecord=123282,localRecord=123572,localWord=2376,wrappers=ws,D1=D1,D2=D2)))
