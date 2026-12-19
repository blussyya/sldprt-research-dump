"""Locate the source sketch frame and any checked named depth for cap names."""
from collections import Counter, defaultdict
import json
import math
import re
from pathlib import Path
import struct
import sys

root,maps,scripts,report=map(Path,sys.argv[1:5])
scripts=scripts.resolve()
scan_short_poses='--scan-short-poses' in sys.argv[5:]
sys.path[:0]=[str(scripts/f'EXP{k}')for k in (183,192,195,203,225,226,330,458,593)]
from arrays import arrays,inputs,u16
from virtual import recover
from feature_nodes import xml,features_tag,candidates
from end_condition_candidates import profile_poses
from placements import planes
from face_poses import FACE,pose as face_pose
from named_scalars import generic

rows=json.loads(report.read_text())
todo=defaultdict(list)
for r in rows:
    if r['family']=='moEndFace3IntSurfIdRep_c':
        todo[r['file'],r['stream']].append(r)
out=[]
C=Counter()
for f in inputs(root,maps):
    digest=f['sha']
    if not any(h==digest for h,_ in todo):
        continue
    code=f['version']
    kw=next(s for s in f['streams']if s['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(x.get('id')),x.get('Name')):(x.tag,x.get('DissectableChildren')) for x in xml(kw)
           if (x.get('id')or'').isdecimal() and x.get('Name')}
    for s in f['streams']:
        key=digest,s['id']
        if key not in todo:
            continue
        b=s['data']
        lw=planes(next(x for x in f['streams']if x['name']==s['name'].replace('-ResolvedFeatures','-LWDATA')),code)
        F=sorted((a,fid,*names[fid,n])for a,_,fid,n in candidates(b,features_tag(b))if (fid,n)in names)
        by=defaultdict(list)
        for k,(a,fid,typ,child)in enumerate(F):
            by[fid].append((a,F[k+1][0]if k+1<len(F)else len(b),typ,child))
        R=list(arrays(b,code));extra,_=recover(b,code,R);A=sorted(R+[x[0]for x in extra],key=lambda x:x[0])
        dims=list(generic(b,features_tag(b),code))
        known={}
        for q in todo[key]:
            fid=q['owner'];C['typedSideNames']+=1
            if fid not in known:
                accepted=[]
                for a,z,kind,child in by.get(fid,[]):
                    C['owner:'+str(fid)+':'+kind+':'+str(child)]+=1
                    if kind!='Extrusion' or not child or not child.isdecimal():
                        continue
                    child=int(child)
                    for c,e,typ,_ in by.get(child,[]):
                        if typ!='Sketch' or c>=a:
                            continue
                        choices=[g for g in A if c<g[0]<g[1]<e]
                        C['child:'+str(fid)+':'+str(child)+':arrays='+str(len(choices))]+=1
                        if len(choices)!=1:
                            continue
                        pose=profile_poses(b,c,e,code,lw,Counter(),0)
                        options=[]
                        if len({v[2]for v in pose})==1:
                            ref=pose[0][2]
                            O,N,R,_=lw[ref]
                            options.append(('LWDATA',pose[0][0],ref,O,N,R))
                        for m in re.finditer(re.escape(FACE),b[c:e]):
                            p=c+m.end()
                            try:O,N,_,R,_,V,pose_end=face_pose(b,p)
                            except (AssertionError,IndexError,struct.error):continue
                            if pose_end>e or math.dist(N,R[2::3])>1e-12:continue
                            W=tuple(-sum(O[k]*R[k*3+j]for k in range(3)) for j in range(3))
                            if math.dist(W,V)>1e-12:continue
                            options.append(('literalFace',p,None,O,N,R))
                        if not options:
                            for p in range(choices[0][1]+2,e-114):
                                t=u16(b,p-2)
                                short_tag = 0x8000 <= t < 0xffff if scan_short_poses else t == 0x8496
                                if not short_tag or b[p+48]>1:
                                    continue
                                try:O,N,_,R,_,V,pose_end=face_pose(b,p)
                                except (AssertionError,IndexError,struct.error):continue
                                if pose_end>e or math.dist(N,R[2::3])>1e-12:continue
                                W=tuple(-sum(O[k]*R[k*3+j]for k in range(3))for j in range(3))
                                if math.dist(W,V)>1e-12:continue
                                options.append(('repeatedFace',p,t,O,N,R))
                                C['repeatedTag:'+hex(t)]+=1
                        C['pose:'+str(fid)+':'+str(len(options))]+=1
                        if len(options)!=1:
                            continue
                        pose_kind,pose_at,ref,O,N,R=options[0]
                        values=[]
                        begin,stop=a,z
                        for pos,_,v,name,klass in dims:
                            if not begin<pos<stop or name not in ('D1','D2') or klass!='D':
                                continue
                            depth=struct.unpack_from('<d',b,v)[0]
                            if math.isfinite(depth):
                                values.append([pos,v,name,depth])
                        accepted.append((child,pose_kind,pose_at,ref,O,N,values))
                known[fid]=accepted
            if len(known[fid])!=1:
                continue
            C['withSketchAndPose']+=1
            child,pose_kind,pose_at,ref,O,N,values=known[fid][0]
            out.append(dict(q,child=child,poseKind=pose_kind,poseAt=pose_at,reference=ref,origin=O,normal=N,depth=values))
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,indent=1))
