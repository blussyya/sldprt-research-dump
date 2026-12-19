"""Choose source sketch segment candidates for the typed side names."""
from bisect import bisect_right
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct
import sys

root,maps,scripts,report=map(Path,sys.argv[1:5])
scripts=scripts.resolve()
sys.path[:0]=[str(scripts/f'EXP{k}')for k in (183,192,203,225,593)]
from arrays import arrays,inputs,u16
from virtual import recover
from feature_nodes import xml,features_tag,candidates
from end_condition_candidates import profile_poses
from placements import planes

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
                    if kind!='Extrusion' or not child or not child.isdecimal():
                        continue
                    child=int(child)
                    for c,e,typ,_ in by.get(child,[]):
                        if typ!='Sketch' or c>=a:
                            continue
                        choices=[g for g in A if c<g[0]<g[1]<e]
                        if len(choices)!=1:
                            continue
                        pose=profile_poses(b,choices[0][1],e,code,lw,Counter(),0)
                        if len({v[2]for v in pose})!=1:
                            continue
                        ref=pose[0][2]
                        O,N,R,_=lw[ref]
                        g=choices[0]
                        def world(i):
                            u,v=struct.unpack_from('<2d',b,g[2][i][3]+2)
                            return [O[k]+R[k*3]*u+R[k*3+1]*v for k in range(3)]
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
                        accepted.append((child,ref,N,entries))
                known[fid]=accepted
            if len(known[fid])!=1:
                continue
            C['withSketchAndPose']+=1
            child,ref,N,entries=known[fid][0]
            uv=q['keys'][0]
            P=[r for r in entries if r[0]==uv]
            Id=[r for r in entries if r[1]==uv]
            if len(P)==1:C['uniqueP']+=1
            if len(Id)==1:C['uniqueSecondary']+=1
            if len(P)==len(Id)==1 and P!=Id:C['differentChoices']+=1
            out.append(dict(q,child=child,plane=ref,normal=N,primary=P,secondary=Id))
print(json.dumps(dict(counts=C,rows=out),sort_keys=True,indent=1))
