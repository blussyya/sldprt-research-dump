"""Find checked display tails wholly inside previously unassigned intervals."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,json,math,re,struct,sys
from importlib.util import spec_from_file_location,module_from_spec
B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,305,336,271)]
from arrays import inputs
from display_favourite_spans import NAME,WORDS
from post_favourite_settings import IDENTITY,WIDE_EMPTY,FIXED
from display_handle_repeats import strings,short,u16
spec=spec_from_file_location('audit',B/'EXP1056'/'coverage.py')
audit=module_from_spec(spec);spec.loader.exec_module(audit)
ledger={(d,i):r for d,i,r in audit.read(186,'ledger')}
deltas=[{(d,i):r for d,i,j,r in audit.checked(n,'delta')if j is None}for n in audit.ATLAS_DELTAS]
limits=defaultdict(list)
for h,(c,_,_,_,ss)in audit.read(186,'atlas').items():
 d=h[:8]
 for i,(kind,size,_) in enumerate(ss):
  if kind!='Config-N-ResolvedFeatures':continue
  rows=ledger[d,i]
  for dl in deltas:
   if (patch:=dl.get((d,i))):rows=audit.merge(rows,patch,size)
  limits[d,i]=[(a,z)for a,z,label,*_ in rows if label=='outside' and z-a>=676]
independent=defaultdict(set)
for n in (305,336,358):
 for r in json.loads(gzip.decompress((B/f'EXP{n}'/'ranges.json.gz').read_bytes())):
  if n==305:
   if r[7]=='short':independent[r[0][:8],r[1]].add(r[4])
  else:independent[r[0][:8],r[1]].add(r[3]-10 if n==336 else r[3])
n0=re.compile(re.escape(b'\xff\xff\x01\x00\x12\x00moFavoriteHandle_c'))
identity=re.compile(re.escape(IDENTITY))
fix=defaultdict(Counter);result=[];by=defaultdict(Counter);literals=defaultdict(set)
for f in inputs(*map(Path,sys.argv[1:])):
 d,c=f['sha'][:8],f['version']
 if c not in FIXED:continue
 for s in f['streams']:
  k=d,s['id'];b=s['data']
  if s['type']!='Config-N-ResolvedFeatures':continue
  for m in re.finditer(re.escape(NAME+WORDS),b):
   x=m.end()
   if x+FIXED[c]<=len(b) and b[x+70:x+142]==IDENTITY:
    plain=b[x:x+FIXED[c]]
    literals[c,sha256(plain).hexdigest()].add(k)
  known={u16(b,t) for t in independent[k] if 0<=t<len(b)-10 and short(b,t)and b[t+2:t+10]==WORDS}
  literal=[m.start()for m in n0.finditer(b)]
  t0=[198,202,206,210,306,310]+([326]if c>=9000 else [])+([370]if c>=11000 else [])
  for aa,zz in limits[k]:
   for m in identity.finditer(b,aa,min(zz+410,len(b))):
    at=m.start()-80;x=at+10
    if at<aa or at+2>=zz or not short(b,at) or b[at+2:x]!=WORDS:continue
    if any(b[x+o:x+o+4]!=WIDE_EMPTY for o in t0):continue
    if b[x+20:x+28]!=b[x+36:x+44]:continue
    for width in (282,310):
     q=at-width
     if not aa<=q<zz or x+FIXED[c]>zz:continue
     opts=[m1.start()+max(aa,q-2048) for m1 in re.finditer(rb'\xff\xfe\xff',b[max(aa,q-2048):q])]
     initial=[p for p in opts if (z:=strings(b,p))is not None and z[-1]==q]
     if len(initial)!=1:continue
     unt=struct.unpack_from('<3d',b,q)
     if abs(math.hypot(*unt)-1)>1e-12 or not all(math.isfinite(v)for v in unt):continue
     if b[q+48:q+56]!=struct.pack('<d',-1):continue
     points=[struct.unpack_from('<3d',b,q+off)for off in (56,80,104,128)]
     if not all(math.isfinite(v)for p in points for v in p):continue
     axis=struct.unpack_from('<3d',b,q+194)if width==310 else None
     unit=axis is not None and all(math.isfinite(v)for v in axis) and abs(math.hypot(*axis)-1)<=1e-12
     zero=axis is not None and all(v==0 for v in axis)
     early=struct.unpack_from('<d',b,q+40)[0]
     projected=total=shifted=None
     exact=copy=False
     if unit and early==0 and points[0]==points[1]and points[2]==points[3]and math.dist(points[0],points[2])>1e-12:
      projected=abs(sum((y-x)*w for x,y,w in zip(points[0],points[2],axis)))
      total=math.dist(points[0],points[2])
      stored,footer=(struct.unpack_from('<d',b,q+off)[0]for off in (274,298))
      exact=projected>1e-12 and abs(stored-projected)<=1e-9
      copy=exact and abs(footer-projected)<=1e-9
      shifted=abs(stored-(projected+1e-6))<=1e-9
     digest=sha256(b[x:x+FIXED[c]]).hexdigest()
     tag=u16(b,at);key=(width,int(tag in known),int(bool(literal)),int(x+FIXED[c]<=zz))
     by[k][key]+=1
     fix[width][key[1:]]+=1
     result.append([d,s['id'],c,aa,zz,initial[0],q,at,tag,int(tag in known),x+FIXED[c],digest,
                    int(unit),int(zero),projected is not None,int(exact),int(copy),
                    int(projected is not None and projected<total-1e-9),int(bool(shifted))])
counts=Counter()
checked=[]
for r in sorted(result):
 d,i,c,a,z,start,q,at,tag,known,end,digest,unit,zero,paired,exact,copy,oblique,shifted=r
 sameStream=(d,i) in literals[c,digest]
 anyLiteral=bool(literals[c,digest])
 counts.update(tails=1,unit=unit,zero=zero,paired=paired,projection=exact,copiedProjection=copy,
               oblique=oblique,shifted=shifted,literalPayload=anyLiteral,sameStreamLiteralPayload=sameStream,
               existingTagWitness=known,selected=bool(exact or anyLiteral or known))
 checked.append([*r[:11],unit,zero,int(paired),exact,copy,oblique,shifted,int(anyLiteral),int(sameStream)])
assert len(checked)==len({(r[0],r[1],r[6])for r in checked})
print(json.dumps(dict(counts=counts,by=[[*k,[[*a,v]for a,v in sorted(o.items())]]for k,o in sorted(by.items())],
                      totals={k:[[list(p),n]for p,n in sorted(v.items())]for k,v in fix.items()},rows=checked),indent=1))
