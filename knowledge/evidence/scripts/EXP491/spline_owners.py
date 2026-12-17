"""EXP-491. Join the declared spline data to counted sketch rows."""
from pathlib import Path
from collections import Counter,defaultdict
import struct,sys,re,json,math
P=Path(__file__).resolve().parents[1];sys.path[:0]=[str(P/f'EXP{i}') for i in (183,184,187,192,307,406,474)]
from arrays import inputs,arrays,u16,u32
from virtual import recover
from later import extra
from splines import payload
from spline_native_checks import ends
from profile_wire_prefix import declared
from broader_sketch_arrays import broad
S=declared('cptsSplineList_c')
M=declared('modifSplineList_c')
def run(root,maps):
 result=[];g=defaultdict(Counter)
 for f in inputs(root,maps):
  d,code=f['sha'][:8],f['version']
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   b=s['data']
   if S not in b and M not in b:continue
   direct=list(arrays(b,code)); recoveries,_=recover(b,code,direct)
   sk=sorted([*[(*r,'ordinary') for r in direct],*[(*r[0],'recovered') for r in recoveries]])
   prior={(x[0],x[1]) for x in sk}
   for a,z,pts,(L,A) in broad(b,code):
    if (a,z) not in prior:
     sk.append((a,z,pts,L,A,False,'alternateMarker'));prior.add((a,z))
   starts=defaultdict(list)
   for a,z,pts,L,A,kind,route in sk:
    try:plus=extra(b,z,code)
    except (AssertionError,IndexError,struct.error,ValueError):continue
    for j,(t,x,q,data,flags,_) in enumerate(plus):
     starts[q+2].append([a,z,pts,t,x,q,data,flags,route,j])
   for m in re.finditer(b'|'.join(re.escape(x) for x in (S,M)),b):
    a=m.start()
    cl=m[0][6:].decode()
    G=g[cl]
    G['declarations']+=1
    try:start,h,handles,cl,geom=payload(b,a-2,len(b),range(65536),False)
    except (AssertionError,IndexError,struct.error,UnicodeError,ValueError):
     G['unread']+=1;continue
    matches=starts[a]
    G['hasOneOwner']+=len(matches)==1
    G['hasNoOwner']+=len(matches)==0
    G['hasMultipleOwners']+=len(matches)>1
    if len(matches)!=1:
     result.append([d,s['id'],code,cl,a,h,len(handles),None,None])
     continue
    row,z,pts,t,x,q,m0,flags,route,j=matches[0]
    G['ownerFrom'+route.capitalize()]+=1
    G['ordinalZero']+=j==0
    G['handleSlotsWithinOwner']+=all(i<len(pts) for i in handles)
    first,last=struct.unpack_from('<HH',b,m0)
    G['exactEndpointSlots']+=[handles[0],handles[-1]]==[first,last]
    G['exactEndpointSlotsAfterShift']+=[handles[0]+1,handles[-1]+1]==[first,last]
    G['endpointSlotsMatchRawIds']+=[handles[0],handles[-1]]==[u32(b,pts[k][1]+6) for k in (first,last)]
    local=[(*struct.unpack_from('<dd',b,pts[k][3]+2),0.) for k in (first,last)]
    questions=None
    if geom:
     xyz=ends(geom); pe=local
     d0,d1=[tuple(v-w for v,w in zip(y,x)) for y,x in zip(xyz,pe)]
     de=math.dist(d0,d1)
     err=max(math.dist(a,b) for a,b in zip(xyz,pe))
     err2=max(math.dist(a[:2],b[:2]) for a,b in zip(xyz,pe))
     errev=max(math.dist(a,b) for a,b in zip(xyz,pe[::-1]))
     G['geometryChecked']+=1
     G['geometryMatch1nm']+=err<=1e-9
     G['geometryXYMatch1nm']+=err2<=1e-9
     G['geometryMatch100nm']+=err<=1e-7
     G['geometryMatch1um']+=err<=1e-6
     G['geometryMatchSwapped1nm']+=errev<=1e-9
     G['sameDisplacementAt1nm']+=de<=1e-9
     questions=[err,err2,errev,de,abs(d0[2]),abs(d1[2]),len(geom[7])]
    result.append([d,s['id'],code,cl,a,h,len(handles),
      [row,z,x,q,m0,route,j,[first,last],[handles[0],handles[-1]]],questions])
 return dict(counts=g,data=sorted(result))
if __name__=='__main__':
 print(json.dumps(run(*map(Path,sys.argv[1:3])),sort_keys=True,indent=2))
