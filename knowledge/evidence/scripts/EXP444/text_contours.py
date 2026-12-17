"""EXP-444. Check planar text contours and their placement count."""
from pathlib import Path
import sys,re,struct,collections as C,math,gzip,json,hashlib
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/'EXP367'))
from dimension_text_fonts import DIMENSION_TEXT,FONT,wchar,short,inputs
u32=lambda b,q:struct.unpack_from('<I',b,q)[0]
u32s=lambda b,q,n:struct.unpack_from('<'+'I'*n,b,q)
triples=lambda b,q,n:list(struct.iter_unpack('<3d',b[q:q+24*n]))
def outline(b, at):
 if at<36 or at+4>len(b):return
 if u32(b,at-36)!=1 or b[at-8:at]!=struct.pack('<d',1):return
 n=u32(b,at)
 if not 1<=n<=400 or at+4+4*n>len(b):return
 q=at+4
 counts=u32s(b,q,n)
 if min(counts)<1 or max(counts)>400:return
 q+=4*n
 g=sum(counts)
 if q+8*g>len(b):return
 types=u32s(b,q,g)
 q+=4*g
 lengths=u32s(b,q,g)
 if set(types)-{1,2} or not all(k==2 if t==1 else 3<=k<=400 and k%2==1 for t,k in zip(types,lengths)):return
 q+=4*g
 first=q
 end=q+24*sum(lengths)
 if end>len(b):return
 groups=[]
 for j,k in zip(types,lengths):
  T=triples(b,q,k)
  if len(T)!=k or any(z!=0 or not math.isfinite(x) or not math.isfinite(y) for x,y,z in T):return
  groups.append(T)
  q+=24*k
 i=0
 exact=0
 within=0
 gap=0.0
 for m in counts:
  G=groups[i:i+m]
  i+=m
  for a,v in zip(G,G[1:]+G[:1]):
   exact+=a[-1]==v[0]
   s=math.dist(a[-1],v[0])
   within+=s<=1e-10
   gap=max(s,gap)
 if q+12>len(b):
  return
 tag1,tag2,nplacements=u32s(b,q,3)
 if (tag1,tag2)!=(0,1) or not 1<=nplacements<=400:
  return
 anchors=q+12
 distribution=anchors+24*nplacements
 directions=distribution+4*nplacements
 after=directions+24*nplacements
 if after>len(b):
  return
 shares=u32s(b,distribution,nplacements)
 if sum(shares)!=n:
  return
 locations=triples(b,anchors,nplacements)
 axes=triples(b,directions,nplacements)
 if any(not all(map(math.isfinite,p)) for p in locations+axes):
  return
 unitError=max(abs(math.hypot(*v)-1) for v in axes)
 if unitError>1e-12:
  return
 return dict(contours=n,segments=g,points=sum(lengths),exact=exact,within=within,gap=gap,
             typeCount=C.Counter(types),combinations=C.Counter(f'{j}/{k}' for j,k in zip(types,lengths)),
             placements=nplacements,emptyPlacements=shares.count(0),unitError=unitError,
             start=at,counts=at+4,types=at+4+4*n,perPiece=at+4+4*n+4*g,first=first,
             geometryEnd=end,anchors=anchors,distribution=distribution,directions=directions,end=after)
def discover(b,c):
 for m in re.finditer(re.escape(DIMENSION_TEXT),b):
  p=m.end()
  t=wchar(b,p)
  if t is None:continue
  q,_=t; a=q+28
  if not a+2<len(b):continue
  if b.startswith(FONT,a):x=a+len(FONT)
  elif short(b,a):x=a+2
  else:continue
  r=wchar(b,x)
  if r is None or not r[1]:continue
  end,_=r
  z=end+(68 if c>=17000 else 64)
  yield m.start(),z
PREFIX=re.compile(re.escape(struct.pack('<d',1))+rb'(?=[\x01-\xff]\x00\x00\x00)')


def main(root,maps,out):
 totals=C.Counter()
 records=[]
 for f in inputs(root,maps):
  for s in f['streams']:
   if s['type'] not in ('Config-N-ResolvedFeatures','Config-N','DisplayLists'):
    continue
   d,c=f['sha'],f['version']
   b=s['data']
   known=dict((z+36,m) for m,z in discover(b,c))
   totals['literalFonts']+=len(known)
   totals['extractedStreams']+=1
   for hit in PREFIX.finditer(b):
    at=hit.end()
    o=outline(b,at)
    if not o or o['segments']!=o['exact']:
     continue
    totals['records']+=1
    totals['anchored']+=at in known
    totals['bytes']+=o['end']-o['start']
    for k in (-4,-2,2,4):
     totals[f'shift{k}']+=bool(outline(b,at+k))
    records.append([d,s['id'],c,known.get(at),o])
 raw=json.dumps(sorted(records),separators=(',',':'),sort_keys=True).encode()
 out.write_bytes(gzip.compress(raw,mtime=0))
 print(json.dumps(dict(counts=totals,rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
 main(*map(Path,sys.argv[1:]))
