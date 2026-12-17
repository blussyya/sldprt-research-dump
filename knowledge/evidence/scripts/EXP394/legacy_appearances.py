"""EXP-394. Check copied appearance prefixes and bodies in old displays."""
import collections,gzip,hashlib,json,re,sys,zlib
from pathlib import Path
B = Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/f'EXP{n}') for n in (183,327,370,380)]
from arrays import inputs
from repeated_appearances import WIDE,appearance,prefix
from root_visual_component import tail
from lookup_atlas import read,checked,merge,ATLAS_DELTAS
tab=collections.defaultdict(list)
for n in (*ATLAS_DELTAS,387,391):
 for d,i,j,r in checked(n,'delta'):
  if j is not None:tab[d,i,j].append(r)
outside={}
for d,(_,_,_,_,streams) in read(186,'atlas').items():
 for i,(family,n,parts) in enumerate(streams):
  if family!='DisplayLists__ZLB':continue
  for j,p in enumerate(parts):
   pre=p[-1]
   for rs in tab[d[:8],i,j]:pre=merge(pre,rs,p[4])
   outside[d,i,j]=[(a,z) for a,z,k,*_ in pre if k=='outside']
C=collections.defaultdict(collections.Counter); R=[]
for f in inputs(*map(Path,sys.argv[1:3])):
 d=f['sha']; v=f['version']; c=C[v]
 others=[(s['type'],s['data']) for s in f['streams'] if s['type'] in ('VisualStates','Config-N','CMgr')]
 for s in f['streams']:
  if s['type']!='DisplayLists__ZLB':continue
  for j,p in enumerate(s['parts']):
   b=b''.join(zlib.decompress(s['data'][a+8:z]) for a,z,*_ in p['chunks'])
   for a,z in outside[d,s['id'],j]:
    for m in re.finditer(re.escape(WIDE),b[a:z]):
     x=a+m.start()
     q=prefix(b,x)
     if q is None:continue
     rgb,first,second,t=q
     if x-12<a or t>z:
      c['crossesPriorRange']+=1
      continue
     c['prefix']+=1
     body=appearance(b,t,z)
     ss=b[x-12:t]
     same=sorted({name for name,data in others if ss in data})
     c['samePrefixOtherArchive']+=bool(same)
     nearby=sum(prefix(b,x+k) is not None for k in (-2,2))
     c['shiftedPrefix']+=nearby
     if body is None:
      if not same:continue
      c['onlyPrefixCopied']+=1; c['bytes']+=t-(x-12)
      R.append([d,s['id'],j,v,x-12,x,first,second,t,None,None,None,same])
      continue
     spans,width,lead=body
     y=spans[-1]
     if y>z:continue
     c['appearance']+=1;c['bytes']+=y-(x-12)
     tb=tail(b,y,y+36,v) if y+36<=z and v in (6000,7000) else None
     if tb is not None:
      c['tail']+=1; c['bytes']+=36
     R.append([d,s['id'],j,v,x-12,x,first,second,t,spans,lead,tb,same])
data=json.dumps(sorted(R),separators=(',', ':')).encode()
Path(sys.argv[3]).write_bytes(gzip.compress(data,mtime=0))
print(json.dumps(dict(byCode={k:v for k,v in C.items() if v},rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))
