"""Locate one literal support frame in an indexed extrusion sketch."""
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import re
import struct
import sys

root,maps,scripts=map(Path,sys.argv[1:4])
scripts=scripts.resolve()
sys.path[:0]=[str(scripts/f'EXP{k}')for k in (183,192,203,226)]
from arrays import arrays,inputs,u16
from feature_nodes import candidates,features_tag,xml
from face_poses import FACE,pose
from virtual import recover

counts=Counter()
out=[]
for f in inputs(root,maps):
    counts['files']+=1
    if f['sha'].startswith('4803f393'):
        continue
    kw=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
    if not kw:
        continue
    names={(int(n.get('id')),n.get('Name')):(n.tag,n.get('DissectableChildren')) for n in xml(kw)
           if (n.get('id')or'').isdecimal() and n.get('Name')}
    for s in f['streams']:
        b=s['data']
        if s['type']!='Config-N-ResolvedFeatures' or FACE not in b:
            continue
        try:
            feat=sorted((a,fid,*names[fid,n])for a,_,fid,n in candidates(b,features_tag(b))if (fid,n)in names)
        except (AssertionError,ValueError,struct.error,IndexError,UnicodeError):
            counts['unreadableFeatureIndex']+=1
            continue
        links=defaultdict(set)
        for _,fid,kind,child in feat:
            if kind=='Extrusion' and child and child.isdecimal():
                links[int(child)].add(fid)
        wanted={k:next(iter(v)) for k,v in links.items() if len(v)==1}
        if not wanted:
            continue
        try:
            main=list(arrays(b,f['version']))
            extra,_=recover(b,f['version'],main)
            group=main+[q[0] for q in extra]
        except (AssertionError,ValueError,struct.error,IndexError,UnicodeError):
            counts['unreadableSketchArrays']+=1
            continue
        for j,(a,fid,kind,child) in enumerate(feat):
            if kind!='Sketch' or fid not in wanted:
                continue
            z=feat[j+1][0] if j+1<len(feat)else len(b)
            matches=[g for g in group if a<g[0]<g[1]<z]
            if len(matches)!=1:
                continue
            (g,)=matches
            placements=[]
            for m in re.finditer(re.escape(FACE),b[g[1]:z]):
                p=g[1]+m.end()
                try:O,N,_,R,_,V,end=pose(b,p)
                except (AssertionError,ValueError,struct.error,IndexError):continue
                if end>z or math.dist(N,R[2::3])>1e-12:continue
                W=tuple(-sum(O[k]*R[k*3+h]for k in range(3))for h in range(3))
                if math.dist(W,V)>1e-12:continue
                placements.append((p,O,N,R))
            if len(placements)!=1:
                continue
            p,O,N,R=placements[0]
            def world(i,sgn):
                u,v=struct.unpack_from('<2d',b,g[2][i][3]+2)
                return [O[k]+sgn*(R[k*3]*u+R[k*3+1]*v)for k in range(3)]
            entries=[]
            for role,list0 in [('line',g[3]),('arc',g[4])]:
                for r in list0:
                    key=struct.unpack_from('<I',b,r[1])[0]
                    C=struct.unpack_from('<HH',b,r[3])
                    if role=='arc':C=(*C,u16(b,r[2]))
                    if max(C)>=len(g[2]):continue
                    entries.append([key,role,r[1],*[list(map(lambda i:world(i,sign),C))for sign in (1,-1)]])
            if entries:
                out.append(dict(file=f['sha'],stream=s['id'],code=f['version'],owner=wanted[fid],child=fid,
                                pose=p,oblique=sum(abs(v)>1e-10 for v in N)>1,normal=N,entries=entries))
print(json.dumps(dict(counts=counts, rows=out),indent=1))
