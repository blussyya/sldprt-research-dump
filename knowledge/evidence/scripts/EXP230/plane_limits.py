"""EXP-230. Compare plane limits with embedded native face extents."""
import bisect
import hashlib
import json
import math
import struct
import sys
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'EXP228'))
from repeat_faces import placements
from face_poses import pose,inputs,dot


def box(geo,n,o,m,t):
 if not geo or not ('n' in geo and 'o' in geo):return
 if abs(abs(dot(n,geo['n']))-1)>1e-12 or abs(dot(n,tuple(a-b for a,b in zip(o,geo['o']))))>1e-9:return
 if geo['unsupported']:return 'curve'
 uv=[[],[]]
 for p in geo['pts']:
  for i in (0,1):uv[i].append(dot(p,m[i::3])+t[i])
 for p,ax,_,r in geo['rings']:
  for i in (0,1):
   a=m[i::3]; ch=dot(p,a)+t[i]
   h=r*math.sqrt(max(0.,1-dot(ax,a)**2))
   uv[i].extend([ch-h,ch+h])
 if any(not k for k in uv):return 'empty'
 return tuple(y for vals in uv for y in (max(vals),min(vals)))


def main(root,maps,native):
 ns=defaultdict(list); count=Counter(); samples=defaultdict(list); by=defaultdict(Counter)
 for d,i,a,z,geo in json.loads(native.read_bytes()):
  ns[d,i].append((a,z,geo))
  count['frames']+=1
  count['intactPlane']+=bool(geo and 'n' in geo)
 seen=set()
 for f in inputs(root,maps):
  d=f['sha']
  if d in seen:continue
  seen.add(d)
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   b=s['data']; _,rows=placements(b,f['version'])
   frames=sorted(ns[d,s['id']]); starts=[a for a,z,g in frames]
   prev=-1; distinct=set()
   for a,p,x,z,q,c,e,flag,*rest in sorted(rows):
    o,n,_,m,at,t,_end=pose(b,p)
    vals=struct.unpack_from('<4d',b,at+33)
    count['placements']+=1
    save=by[f['version']]
    save['placements']+=1
    k=bisect.bisect_left(starts,a)
    for label,j in [('next',k),('prior',k-1),('prior2',k-2)]:
     if not 0<=j<len(frames): continue
     fa,fz,g=frames[j]
     if label=='prior' and fz<prev:
      count['sameFrameRepeated']+=1
      continue
     if label=='prior' and fa>=prev:
      count['inside']+=1
     coords=box(g,n,o,m,t)
     if coords is None: continue
     count[label+'Plane']+=1
     if label=='prior':
      save['coplanar']+=1
     if isinstance(coords,str):
      count[label+coords]+=1
      continue
     count[label+'Box']+=1
     if label=='prior':
      distinct.add(j)
      save['boundsTested']+=1
      samples['gap'].append(a-fz)
     a0,b0,c0,d0=coords
     for fac in (0,.05,.025,.1):
      predicted=(a0+fac*(a0-b0),b0-fac*(a0-b0),c0+fac*(c0-d0),d0-fac*(c0-d0))
      err=max(abs(a-b) for a,b in zip(vals,predicted))
      count[label+'err'+str(fac)]+=err<=1e-9
      if label=='prior' and fac==.05:
       count[label+'errMicro']+=err<=1e-6
       save['boundsMatch5pct']+=err<=1e-9
       samples['err5'].append(err)
       if err>1e-9 and len(samples['errCases'])<20:
        samples['errCases'].append([d[:8],s['id'],p,err,a-fz,vals,coords,len(g['rings']),len(g['pts'])])
    prev=z
   count['distinctPrior']+=len(distinct)
 sourceSHA256=hashlib.sha256(native.read_bytes()).hexdigest()
 summary={k:{'min':min(v),'max':max(v)} if k!='errCases' else v for k,v in samples.items()}
 print(json.dumps(dict(count=count,summary=summary,bySaveCode=by,sourceSHA256=sourceSHA256),indent=2,sort_keys=True))
if __name__=='__main__':
 main(*map(Path,sys.argv[1:]))
