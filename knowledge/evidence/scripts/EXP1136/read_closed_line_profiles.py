"""Select closed line-only extrusion profiles without a display or native witness."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,192,203,225,458,593)]
from arrays import arrays,inputs,u32
from end_condition_candidates import select,ERRORS
from feature_nodes import candidates,features_tag,xml
from named_scalars import generic
from placements import pose
from virtual import recover

T=1e-12


def orient(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def is_simple(points):
    if any(not math.isfinite(x)for q in points for x in q):
        return False
    edges=list(zip(points,points[1:]+points[:1]))
    if any(math.dist(a,b)<=1e-9 for a,b in edges):
        return False
    for i,(a,b) in enumerate(edges):
        for j,(c,d) in enumerate(edges):
            if j<=i+1 or (i==0 and j==len(edges)-1):
                continue
            if all(max(min(a[t],b[t]),min(c[t],d[t]))<=min(max(a[t],b[t]),max(c[t],d[t]))for t in (0,1)):
                if orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0:
                    return False
    return True


def main(root,maps,legacy_four_byte_prefix=False):
    sel=select(root,maps,extra_sketches=True)
    W={(r[1],r[3]):r for r in sel['rows']if r[5]==0 and r[11]}
    counts=Counter()
    output=[]
    for f in inputs(root,maps):
        h,code=f['sha'],f['version']
        if not any(a==h for a,_ in W):
            continue
        kw=next(s for s in f['streams']if s['type'] in ('KeyWords','KeyWords__ZLB'))
        info={(int(x.get('id')),x.get('Name')):(x.tag,x.get('DissectableChildren'))for x in xml(kw)
              if x.get('id')and x.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            r=W.get((h,i))
            if r is None:
                continue
            counts['candidate']+=1
            end,at,plane,O,N=r[4],r[6],r[7],r[8],r[9]
            rev=struct.unpack_from('<I',b,end+10)[0]
            if b[end+2]!=1 or rev not in (0,1):
                counts['wrongEnd']+=1
                continue
            tag=features_tag(b)
            obs=[(a,j,*info[j,n])for a,_,j,n in candidates(b,tag)if (j,n)in info]
            ex,=[o for o in obs if o[2]=='Extrusion']
            start,owner,_,child=ex
            if child and child.isdecimal():
                sk=[x for x in obs if x[1]==int(child) and x[2]=='Sketch'and x[0]<at<start]
            else:
                prior=[x for x in obs if x[2]=='Sketch'and x[0]<at<start]
                sk=[max(prior)]if prior else []
            if len(sk)!=1:
                counts['noProfileSketch']+=1
                continue
            u,child,*_=sk[0]
            iend=min((x[0]for x in obs if x[0]>start),default=len(b))
            depth=[p for q,_,p,n,k in generic(b,tag,code)if start<q<iend and n=='D1'and k=='D']
            if len(depth)!=1:
                counts['noUniqueD1']+=1
                continue
            d,=depth
            if legacy_four_byte_prefix and 6000<=code<=9000:
                d+=4
            D1=struct.unpack_from('<d',b,d)[0]
            if not math.isfinite(D1)or not 1e-9<=D1<=1000:
                counts['badD1']+=1
                continue
            mat=pose(b,at,code)[5]
            if math.dist(N,mat[2::3])>T:
                counts['badPoseNormal']+=1
                continue
            det=(mat[0]*(mat[4]*mat[8]-mat[5]*mat[7])-mat[1]*(mat[3]*mat[8]-mat[5]*mat[6])
                 +mat[2]*(mat[3]*mat[7]-mat[4]*mat[6]))
            if abs(abs(det)-1)>T:
                counts['badPose']+=1
                continue
            try:
                A=list(arrays(b,code));extra,_=recover(b,code,A)
            except ERRORS:
                counts['arraysError']+=1
                continue
            X=[x for x in A+[gross[0]for gross in extra]if u<x[0]<x[1]<start]
            if len(X)!=1:
                counts['wrongArrayCount']+=1
                continue
            a,z,pts,lines,arcs,declared=X[0]
            xy=[struct.unpack_from('<2d',b,x[3]+2)for x in pts]
            good=lambda x:u32(b,x[1]) and not u32(b,x[4])&1
            E=[(x[1],u32(b,x[1]),*struct.unpack_from('<HH',b,x[3]))for x in lines if good(x)]
            if any(good(x)for x in arcs)or not 3<=len(E)<=32 or len({x[1]for x in E})!=len(E):
                counts['nonSimpleLines']+=1
                continue
            A=defaultdict(list)
            for q,(_,_,j,k)in enumerate(E):
                A[j].append((q,k));A[k].append((q,j))
            if len(A)!=len(E)or any(len(v)!=2 or j>=len(xy)for j,v in A.items()):
                counts['graphDegree']+=1
                continue
            j=E[0][2]
            used=set()
            ring=[]
            while pick:=(next((t for t in A[j]if t[0]not in used),None)):
                q,k=pick
                used.add(q)
                ring.append((q,j,k));j=k
            if j!=E[0][2] or len(ring)!=len(E):
                counts['multiRing']+=1
                continue
            points=[xy[j]for _,j,_ in ring]
            if not is_simple(points):
                counts['intersectingOrDegenerate']+=1
                continue
            area=sum(x*v-y*u for (x,y),(u,v)in zip(points,points[1:]+points[:1]))/2
            if abs(area)<=T:
                counts['zeroArea']+=1
                continue
            heading=area*det<0
            geometry=[]
            for q,j,k in ring:
                line,key,first,last=E[q]
                forward=(j==first)!=heading
                geometry.append([line,key,forward,
                                 [O[t]+mat[3*t]*xy[first][0]+mat[3*t+1]*xy[first][1]for t in range(3)],
                                 [O[t]+mat[3*t]*xy[last][0]+mat[3*t+1]*xy[last][1]for t in range(3)]])
            output.append(dict(file=h,code=code,stream=i,owner=owner,child=int(child),plane=plane,
                               depthAt=d,depth=D1,reverse=rev,normal=N,lines=geometry))
            counts['sourceProfiles']+=1
    print(json.dumps(dict(counts=counts,rows=sorted(output,key=lambda r:(r['file'],r['stream']))),sort_keys=True,indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:3]),legacy_four_byte_prefix='--legacy-four-byte-prefix' in sys.argv[3:])
