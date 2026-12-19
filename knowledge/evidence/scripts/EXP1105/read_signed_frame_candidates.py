"""Check signed in-plane axis choices on the repeated face poses."""
from collections import Counter, defaultdict
import json
import math
import re
from pathlib import Path
import struct
import sys

root,maps,scripts,report=map(Path,sys.argv[1:5])
scripts=scripts.resolve()
sys.path[:0]=[str(scripts/f'EXP{k}')for k in (183,192,203,225,226,593)]
from arrays import arrays,inputs,u16
from virtual import recover
from feature_nodes import xml,features_tag,candidates
from end_condition_candidates import profile_poses
from placements import planes
from face_poses import FACE,pose as face_pose

rows=json.loads(report.read_text())
todo=defaultdict(list)
for r in rows:
    if r['family']=='moFromSktEnt3IntSurfIdRep_c':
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
                            try:O,N,_,R,_,V,z=face_pose(b,p)
                            except (AssertionError,IndexError,struct.error):continue
                            if z>e or math.dist(N,R[2::3])>1e-12:continue
                            W=tuple(-sum(O[k]*R[k*3+j]for k in range(3)) for j in range(3))
                            if math.dist(W,V)>1e-12:continue
                            options.append(('literalFace',p,None,O,N,R))
                        if not options:
                            for p in range(choices[0][1]+2,e-114):
                                t=u16(b,p-2)
                                if t!=0x8496 or b[p+48]>1:
                                    continue
                                try:O,N,_,R,_,V,z=face_pose(b,p)
                                except (AssertionError,IndexError,struct.error):continue
                                if z>e or math.dist(N,R[2::3])>1e-12:continue
                                W=tuple(-sum(O[k]*R[k*3+j]for k in range(3))for j in range(3))
                                if math.dist(W,V)>1e-12:continue
                                options.append(('repeatedFace',p,t,O,N,R))
                                C['repeatedTag:'+hex(t)]+=1
                        C['pose:'+str(fid)+':'+str(len(options))]+=1
                        if len(options)!=1:
                            continue
                        pose_kind,pose_at,ref,O,N,R=options[0]
                        if pose_kind!='repeatedFace':continue
                        g=choices[0]
                        order,signU,signV=map(int,sys.argv[5:8])
                        def world(i):
                            u,v=struct.unpack_from('<2d',b,g[2][i][3]+2)
                            if order:u,v=v,u
                            return [O[k]+R[k*3]*u*signU+R[k*3+1]*v*signV for k in range(3)]
                        entries=[]
                        for role,line in [('line',g[3]),('arc',g[4])]:
                            for x in line:
                                P,Id=struct.unpack_from('<II',b,x[1])
                                start,end=struct.unpack_from('<HH',b,x[3])
                                if max(start,end)>=len(g[2]):
                                    continue
                                if role=='arc':
                                    pt=u16(b,x[2])
                                    if pt>=len(g[2]):
                                        continue
                                    extra=(world(pt),)
                                else:
                                    extra=()
                                entries.append([P,Id,role,x[1],world(start),world(end),*extra])
                        accepted.append((child,pose_kind,pose_at,ref,O,N,entries))
                known[fid]=accepted
            if len(known[fid])!=1:
                continue
            C['withSketchAndPose']+=1
            child,pose_kind,pose_at,ref,O,N,entries=known[fid][0]
            uv=q['keys'][0]
            P=[r for r in entries if r[0]==uv]
            Id=[r for r in entries if r[1]==uv]
            if len(P)==1:C['uniqueP']+=1
            if len(Id)==1:C['uniqueSecondary']+=1
            if len(P)==len(Id)==1 and P!=Id:C['differentChoices']+=1
            out.append(dict(q,child=child,poseKind=pose_kind,poseAt=pose_at,reference=ref,origin=O,normal=N,primary=P,secondary=Id))
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,indent=1))
