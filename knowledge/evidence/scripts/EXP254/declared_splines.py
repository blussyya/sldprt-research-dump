"""EXP-254. Read declared spline lists outside the previously joined sketch records."""
import collections,gzip,hashlib,json,struct,sys,re,math
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/'EXP187'),str(B/'EXP183')]
from arrays import inputs, u32, u16, arrays
from splines import payload, evaluate
NAME=b'cptsSplineList_c'; KEY=struct.pack('<HHH',65535,1,len(NAME))+NAME
data=json.load(gzip.open(B/'EXP187/ranges.json.gz'))
raw=collections.defaultdict(dict)
rows=[]; stats=collections.Counter(); examples=[]
for r in data:
 if r[3] in ('knotsAndControl','endParameters','extraArray'):
  d,i,a,k,j,p,q,*v=r
  raw[d,i].setdefault((a,j),{})[k]=[p,q,*v]
for f in inputs(*map(Path,sys.argv[1:3])):
 d,code=f['sha'],f['version']
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  b,i=s['data'],s['id']
  for m in re.finditer(re.escape(KEY),b):
   a,z=m.span(); stats['declarations']+=1
   try:
    _,p,ids,decl,r=payload(b,a-2,len(b),range(65536),False)
    if not r:
     stats['noKnotArray']+=1;rows.append([f['sha'],i,code,a,z,p,p+86,p+90]);continue
    cur,kc,e,off,q,degree,K,P,M,V=r
    stats['curves']+=1
    stats['knots']+=len(K);stats['controlPoints']+=len(P);stats['extraValues']+=len(V)
    stats['degree.'+str(degree)]+=1
    stats['mode.'+str(M)]+=1
    ranked=[]
    # Independently recovered sketch lists can agree even when the stored copy differs in its last bit.
    for (start,j),x in raw.get((d[:8],i),{}).items():
     if 'knotsAndControl' not in x:continue
     w,h,c,g=x['knotsAndControl']
     if g!=degree or b[w:c]!=b[cur:kc] or e-kc!=h-c:continue
     t=list(struct.iter_unpack('<ddd',b[c+4:h]))
     peak=max(math.dist(x,y) for x,y in zip(P,t)); same=sum(x==y for x,y in zip(P,t))
     sameWeights='extraArray' in x and tuple(struct.unpack_from('<'+str(len(V))+'d',b,x['extraArray'][0]))==V
     sameBounds='endParameters' in x and b[x['endParameters'][0]:x['endParameters'][1]]==b[off:off+20]
     ranked.append([start,j,peak,same,w,c,h,sameWeights,sameBounds])
    found=[]
    u0,u1=K[degree],K[-degree-1]
    t=P if M==0 else [tuple(x*v for x in row)+(v,) for row,v in zip(P,V)]
    px=[evaluate(K,t,degree,u) for u in (u0,u1)]
    if M!=0:px=[tuple(z/p[-1] for z in p[:-1]) for p in px]
    for q0,q1,pts,lines,arcs,_ in arrays(b,code):
     if q0>=a or max(ids)>=len(pts):continue
     X=[(*struct.unpack_from('<dd',b,slot[3]+2),0.) for slot in pts]
     E=[math.dist(x,X[j]) for x,j in zip(px,(ids[0],ids[-1]))]
     G=[math.dist(x,X[j]) for x,j in zip(px,(ids[-1],ids[0]))]
     found.append([q0,len(pts),E,G])
    if found:
     stats['endpointComparisons']+=1
     nearest=found[-1]
     stats['endpointPassNearest']+=max(nearest[2])<=1e-9
     stats['endpointPassSwappedNearest']+=max(nearest[3])<=1e-9
    stats['copiesAtDifferentOffsets']+=sum(e[4]!=cur and e[2]<=1e-9 for e in ranked)
    stats['alreadyMappedArrays']+=any(e[4]==cur for e in ranked)
    examples.append([d[:8],i,code,a,ids,degree,ranked,found[-1:] if found else []])
    rows.append([f['sha'],i,code,a,z,p,cur,kc,e,off,q,degree,M])
   except (AssertionError,IndexError,ValueError,struct.error) as e:
    examples.append([d[:8],i,code,a,'failed',str(e)]);stats['failed']+=1

blob=json.dumps(rows,separators=(',',':')).encode()
Path(sys.argv[3]).write_bytes(gzip.compress(blob,mtime=0))
print(json.dumps(dict(stats=stats,examples=examples,rangesSHA256=hashlib.sha256(blob).hexdigest()),indent=2,sort_keys=True))
