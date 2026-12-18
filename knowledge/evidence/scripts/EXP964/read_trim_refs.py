import json,pathlib,re,struct,sys
from collections import Counter,defaultdict
P=pathlib.Path
sys.path[:0]=[str(P(__file__).resolve().parents[1]/f'EXP{j}') for j in (203,268)]
from feature_nodes import xml,inputs,candidates,features_tag
from topology_naming_rows import indexed_seconds
A=[b'moSegmRightTrimEdgeIdRep_c',b'moSegmLeftTrimEdgeIdRep_c']
tags={x:struct.pack('<HHH',65535,1,len(x))+x for x in A}
seen=set();out=[]
for f in inputs(*map(P,sys.argv[1:])):
 h=f['sha']
 if h in seen:continue
 seen.add(h)
 proto=[]
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b=s['data'];found=[]
  for x,tag in tags.items():
   found.extend((j.start(),j.end(),x.decode()) for j in re.finditer(re.escape(tag),b))
  if found:proto.append((s,b,sorted(found)))
 if not proto:continue
 K=defaultdict(set);keys=set()
 for s in f['streams']:
  if s['type'] in ('KeyWords','KeyWords__ZLB'):
   for e in xml(s):
    if e.get('id') and e.get('Name'):
     K[int(e.get('id'))].add(e.tag);keys.add((int(e.get('id')),e.get('Name')))
 for S,b,found in proto:
  try:seconds=indexed_seconds(b,f['version'],keys)
  except (ValueError,AssertionError,IndexError):seconds={}
  for a,z,x in found:
   out.append(dict(file=h,code=f['version'],stream=S['id'],at=a,body=z,className=x))
   R=out[-1]
   def check(q,mode,end,extra=None):
    ident,stamp,segment,word=struct.unpack_from('<4I',b,q)
    known=sorted(K.get(ident,[]))
    if not 810000000<=stamp<2000000000 or not 0<=segment<100000 or word!=0:return
    if not known:return
    return dict(mode=mode,fields=q,end=end,feature=ident,stamp=stamp,segment=segment,word=word,
                    role=known,secondPresent=bool(seconds.get(ident)),exactSecond=stamp in seconds.get(ident,()),
                    shifted=[struct.unpack_from('<I',b,q+d)[0] in K for d in (-4,-2,2,4)],details=extra)
   flag,tag,doc=struct.unpack_from('<3H',b,z)
   if 0x8000<tag<0xffff and doc<0x7fff:
    old=check(z+6,'short',z+22,[flag,tag,doc])
    if old:R.setdefault('variants',[]).append(old)
   for p in (z+38,z+42,z+46,z+47):
    if b[p-4:p]!=b'\xff'*4 or b[p:p+3]!=b'\xff\xfe\xff' or not 1<=b[p+3]<=32:continue
    q=p+4+2*b[p+3]
    if q+32>len(b):continue
    try:v=b[p+4:q].decode('utf-16le')
    except UnicodeError:continue
    if not v or any(not c.isprintable() for c in v):continue
    for gap in (12,16):
      p0=q+gap
      rec=check(p0,'literalConfig',p0+16,[p-z,b[p+3],v in ('Default','Standard'),gap,
                                           b[q:p0]!=bytes(gap)])
      if rec:R.setdefault('variants',[]).append(rec)
print(json.dumps(sorted(out,key=lambda r:(r['file'],r['stream'],r['at'])),indent=2))
