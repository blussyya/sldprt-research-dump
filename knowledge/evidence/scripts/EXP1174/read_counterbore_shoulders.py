"""Choose the stored counterbore shoulder radius and plane before reading native trims."""
from collections import defaultdict,Counter
import json,sys
from pathlib import Path
THROUGH={'通孔孔直径','孔直径','貫穿孔直徑','孔直徑','Thru Hole Dia.','Hole Dia.'}


def main(diameters,depths,dims,placements,poses,native_names):
    D=json.loads(diameters.read_text())['rows']
    Z=json.loads(depths.read_text())['rows']
    X={(r['file'],r['stream'],r['owner']):r['values']for r in json.loads(dims.read_text())['rows']}
    P={};W=defaultdict(list);N={}
    for r in json.loads(placements.read_text())['candidates']:
        modes=[(w['child'],w['slot'],False)for w in r['matched']if w['eqSlot']]
        if not modes:
            modes=[(w['child'],w['slot'],True)for w in r['alternate']if w['mode']=='flipU']
        P[r['file'],r['stream'],r['at']]=set(modes)
    for r in json.loads(poses.read_text())['rows']:
        W[r['file'],r['stream'],r['nameAt']].append(r)
    for r in json.loads(native_names.read_text())['rows']:
        N[r[0],r[1],r[3]]=r
    outer=defaultdict(set);depth=defaultdict(set)
    for r in D:
        if r[6]=='counterbore'and r[12]:
            outer[r[0],r[1],r[4]].add(r[10])
    for q in Z:
        if q['role']=='counterbore'and q['maximumLimitErrorMetres']<=1e-9:
            depth[q['file'],q['stream'],q['nameAt']].add(q['declaredDepthMetres'])
    C=Counter();R=[]
    for k,A in sorted(outer.items()):
        if len(A)!=1 or len(depth[k])!=1:continue
        C['outerWithDepth']+=1
        h,i,code,at,owner,[first,slot],n,targets,tags,stamp=N[k]
        dx=4 if 6000<=code<=9000 else 0
        size=set()
        for r in X[h,i,owner]:
            if r['role']=='child'and r['dim']in THROUGH:
                size.update(value for off,value in r['candidates']if off==dx and value>0)
        if len(size)!=1:continue
        inner,=size;out,=A;d0,=depth[k]
        if not inner<out:continue
        C['twoDistinctRadii']+=1
        points={}
        for r in W[k]:
            for child,j,flip in P[k]:
                if child!=r['child']:continue
                v=next((v for v in r['samples']if v[0]==j),None)
                if v is None:continue
                o=v[4][0]if flip else v[3]
                norm=r['normal']
                center=[a-d0*b for a,b in zip(o,norm)]
                points[tuple(center)+tuple(norm)]=(center,norm,r['poseAt'],child,flip)
        if len(points)!=1:continue
        C['uniquePredictedPlane']+=1
        center,n,poseAt,child,flip=next(iter(points.values()))
        R.append(dict(file=h,stream=i,code=code,owner=owner,at=at,slot=slot,first=first,stamp=stamp,targets=targets,
                      child=child,poseAt=poseAt,flip=flip,center=center,normal=n,inner=inner/2,outer=out/2,depth=d0))
    print(json.dumps(dict(counts=C,rows=R),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
