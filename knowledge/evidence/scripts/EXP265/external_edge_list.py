"""EXP-265. Read the counted external-edge reference archive in 15567d51."""
import gzip,hashlib,json,collections,re,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/'EXP199'),str(B/'EXP203'),str(B/'EXP204')]
from feature_nodes import inputs,xml,candidates,features_tag,clock
from child_lists import candidates2
from source_refs import body_width
def decl(s):
 q=s.encode();return struct.pack('<HHH',65535,1,len(q))+q
EXT=decl('moSketchExtRef_w');COMP=decl('moCompEdge_c');EDGE=decl('moEdgeRef_c')
FF16=bytes([255])*16
STAMP=bytes.fromhex('c7cfffffc7cfffff00000000')
def read(b,a,code,first):
 x=a
 if first:
  assert b.startswith(EXT,x);x+=len(EXT)
  y=x;assert b.startswith(COMP,y);p=y+len(COMP)
  tags=None
 else:
  t0,t1=struct.unpack_from('<HH',b,x)
  assert 0x8000<=t0<65535 and 0x8000<=t1<65535
  p=x+4;y=x+2;tags=[t0,t1]
 q=p+2;w=body_width(code);r=q+w
 assert 0x8000<=u16(b,p)<65535 and u16(b,q)==2
 assert b[q+43:q+59]==FF16
 z=r+1
 if first:
  assert b.startswith(EDGE,z);h=z+len(EDGE)
 else:
  t2=u16(b,z)
  assert 0x8000<=t2<65535
  tags.append(t2)
  h=z+2
 hdr=struct.unpack_from('<III',b,h)
 assert hdr in ((1,0,4),(1,0,5))
 assert b[h+20:h+36]==struct.pack('<dd',1e100,1e100) and u16(b,h+36)==0
 s=h+38; t=s+80
 rows=[]
 for j in range(s,t,20):
  g,hdr2=struct.unpack_from('<HH',b,j)
  h2,flags=struct.unpack_from('<HH',b,j+4)
  v,stamp,slot=struct.unpack_from('<III',b,j+8)
  assert 0x8000<=g<65535 and hdr2==0 and 0x8000<=h2<65535 and flags==255
  rows.append([j,g,h2,v,stamp,slot])
 m=h+212;end=m+28
 assert b.startswith(STAMP,m) and u32(b,m+12)==code
 assert b[m+16:end]==bytes(12)
 return [a,y,p,q,r,z,h,s,t,m,end,tags,rows]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
C=collections.Counter(); out=[]; miss=[]; profiles=[]
for f in inputs(*map(Path,sys.argv[1:3])):
 d,code=f['sha'],f['version']
 if code!=11000:continue
 keys={}
 for ss in f['streams']:
  if ss['type'].startswith('KeyWords'):
   keys={int(x.get('id')):x.tag for x in xml(ss) if x.get('id')}
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b,i=s['data'],s['id']
  for g in re.finditer(re.escape(EXT),b):
   a=g.start();n=u16(b,a-2)
   if n<2 or n>4096:continue
   if not b.startswith(COMP,g.end()):continue
   C['candidates']+=1
   rows=[]
   try:
    v=read(b,a,code,True);z=v[-3];rows=[v];sig=None
    for j in range(1,n):
     v=read(b,z,code,False)
     if sig is not None:assert v[-2]==sig
     else:sig=v[-2]
     z=v[-3];rows.append(v)
    assert list(struct.unpack_from('<HH',b,z))!=sig[:2]
   except (AssertionError, IndexError, struct.error, ValueError):
    miss.append([d[:8],i,code,a,n,len(rows)]);continue
   C['closed']+=1
   C['objects']+=len(rows);C['bytes']+=z-(a-2)
   rr=[r for v in rows for r in v[-1]]
   known=collections.defaultdict(set)
   nodes=list(candidates(b,features_tag(b)))
   for j,(x,y,ident,_) in enumerate(nodes):
    if ident not in keys:continue
    lim=nodes[j+1][0] if j+1<len(nodes) else len(b)
    try:
     opts=list(candidates2(b,y,lim,code))
     if len(opts)!=1:continue
     t=opts[0][3]
     sec=clock(b,t+46)
     if sec>0:known[ident].add(sec)
    except (AssertionError, IndexError, UnicodeError,ValueError,struct.error):pass
   C['namingRows']+=len(rr)
   C['nameRefsKnownByFeatureId']+=sum(r[3] in keys for r in rr)
   C['nameRefsWithComparableNodeTime']+=sum(r[3] in known for r in rr)
   C['nameRefsWithMatchedNodeTime']+=sum(r[4] in known[r[3]] for r in rr)
   C['nameRefsWithTimePlusOneMatches']+=sum(r[4]+1 in known[r[3]] for r in rr)
   C['uniqueTimesInList']+=len({r[4] for r in rr})
   # The first numeric value in a naming row is a feature ID. Do not write the time field or names.
   F=collections.Counter(r[3] for r in rr)
   P=collections.Counter((r[1],r[2]) for r in rr)
   W=collections.Counter(v[-3]-v[0] for v in rows)
   profiles.append([d[:8],i,a,z,n,list(W.items()),list(F.items()),len(P)])
   safe=[[*v[:-1],[[r[0],r[3]] for r in v[-1]]] for v in rows]
   out.append([d,i,code,a,z,safe])
raw=json.dumps(sorted(out),separators=(',',':')).encode()
Path(sys.argv[3]).write_bytes(gzip.compress(raw,mtime=0))
print(json.dumps(dict(counts=C,failures=miss,profiles=profiles,
                      rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))
