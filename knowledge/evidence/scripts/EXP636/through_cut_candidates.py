"""EXP-636. Select cut profiles in partially walked feature archives."""
import json,lzma,math,re,struct,sys
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_right
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,191,203,225,226,593,630,633)]
from arrays import u16,arrays
from feature_nodes import inputs,xml,candidates,features_tag
from manager import headers
from placements import planes
from face_poses import FACE,pose,dot
from end_condition_candidates import profile_poses
from feature_body_lists import ERR
from scoped_face_sources import roots
from topology_naming_rows import naming
from component_face_spans import width
from standalone_topology_prefixes import prefix

C=Counter(); by=defaultdict(Counter)
def sig(d):
 return struct.pack('<12H',0,1,0,0,0,d,0,0,1,0,0,0)+bytes.fromhex('000000000100')
MARK={d:re.compile(re.escape(sig(d))) for d in (0,1)}
W=roots([Path(k) for k in sys.argv[4:]])
O=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']; S={s['type']:s for s in f['streams']}; key=S.get('KeyWords') or S.get('KeyWords__ZLB')
 if not key or 'CMgrHdr2' not in S:continue
 try:
  cfg,=[r[4] for r in headers(S['CMgrHdr2']['data'],3400 if c==3800 else c)[0] if r[3]]
 except ERR:continue
 match=re.compile(r'(?:^|/)Config-'+str(cfg)+'-')
 LW=next((s for s in f['streams'] if s['type']=='Config-N-LWDATA' and match.search(s['name'])),None)
 try: lw=planes(LW,c) if LW is not None else {}
 except ERR:lw={}
 names={(int(k.get('id')),k.get('Name')):k.tag for k in xml(key) if k.get('id') and k.get('Name')}
 for s in f['streams']:
  i,b=s['id'],s['data']
  if not match.search(s['name']) or not (scope:=W.get((d[:8],i))):continue
  g=by[c]
  try:
   objs=[(a,z,k,names[k,n]) for a,z,k,n in candidates(b,features_tag(b)) if (k,n) in names]
   offs=[r[0] for r in objs]
   arr=list(arrays(b,c))
  except ERR:
   g['arraysUnreadable']+=1;continue
  for a,q in sorted(scope):
   g['literalScopeHeaders']+=1
   j=bisect_right(offs,a)-1
   if j<1 or objs[j-1][3]!='Sketch' or objs[j][3] not in ('Extrusion','Cut'):continue
   node=offs[j]
   sb=offs[j-1]
   stop=offs[j+1] if j+1<len(offs) else len(b)
   np=q+width(c)+4
   nm=naming(b,np+38) if prefix(b,np) else None
   if not nm or not any(r[2]==nm[-2] for r in objs[:j]):continue
   options=[(m.start(),direct) for direct,rx in MARK.items() for m in rx.finditer(b,np+56,stop)
            if 0x8000<=u16(b,m.start()-2)<65535]
   g['matchedAnyThroughHeader']+=bool(options)
   if len(options)!=1:continue
   g['oneHeader']+=1
   p,side=options[0]
   opts=[(r,u,v,x) for h,r,u,v,x,_ in arr if sb<h<node]
   if len(opts)!=1:continue
   g['uniquePriorArray']+=1
   end,pts,lines,arcs=opts[0]
   cs=[]
   for _,_,z,h,_,_ in arcs:
    a,k,flag=struct.unpack_from('<HHH',b,h)
    ci=u16(b,z)
    if a!=k or not flag or max(a,ci)>=len(pts):continue
    base=struct.unpack_from('<2d',b,pts[ci][3]+2)
    pt=struct.unpack_from('<2d',b,pts[a][3]+2)
    rad=math.dist(base,pt)
    if all(math.isfinite(y) for y in (*base,*pt,rad)) and rad>1e-9:
     cs.append((base,rad))
   if not cs:continue
   g['fullCircles']+=len(cs)
   poses=[]
   for pos,z,k,(org,n) in profile_poses(b,end,node,c,lw,g,1):
    if k not in lw:continue
    poses.append((pos,lw[k][2],lw[k][3],'lw'))
   for m in re.finditer(re.escape(FACE),b[end:node]):
    off=end+m.end()
    try:o,n,_,mat,_,v,z=pose(b,off)
    except ERR:continue
    if math.dist(tuple(-dot(o,mat[k::3]) for k in range(3)),v)>1e-12:continue
    if math.dist(mat[2::3],n)>1e-12:continue
    poses.append((off,mat,v,'facePose'))
   if len(poses)!=1:continue
   g['uniquePose']+=1
   loc,R,v,origin=poses[0]
   normal=R[2::3]
   centres=[([R[k*3]*(x-v[0])+R[k*3+1]*(y-v[1])-R[k*3+2]*v[2] for k in range(3)],normal,r) for (x,y),r in cs]
   O.append([d,i,c,node,a,p,side,loc,origin,centres])
for g in by.values():C.update(g)
Path(sys.argv[3]).write_text(json.dumps({'counts':C,'byCode':by,'rows':O}))
