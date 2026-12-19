"""Build planar side triangles from one source contour and a checked signed extrusion."""
from bisect import bisect_left
from collections import Counter,defaultdict
from pathlib import Path
import json,math,struct,sys
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,192,195,203,225,226)]
from arrays import arrays,inputs,u32
from virtual import recover
from parameters import candidates,features_tag,keyword
from placements import pose
from face_poses import pose as face_pose
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)

def geometry(b,A):
    _,_,P,L,R,_=A
    ps=[struct.unpack_from('<2d',b,q[3]+2)for q in P]
    lines=[(u32(b,q[1]),q[1],*struct.unpack_from('<2H',b,q[3]))for q in L if u32(b,q[1]) and not u32(b,q[4])&1]
    if any(u32(b,q[1])and not u32(b,q[4])&1 for q in R):
        return None,'arcBoundary'
    if len(lines)<3 or any(i==j or max(i,j)>=len(ps)for _,_,i,j in lines):
        return None,'smallOrMalformed'
    if len({r[0] for r in lines})!=len(lines):return None,'reusedSegmentId'
    adjacent=defaultdict(list)
    for k,e in enumerate(lines):
        for i in e[2:]:adjacent[i].append(k)
    if any(len(v)!=2 for v in adjacent.values()):return None,'multipleDegree'
    first=lines[0][2];p=first;k=0;ring=[];seen=set()
    while k not in seen:
        seen.add(k);e=lines[k];q=e[2]if p==e[3]else e[3]
        ring.append([k,p,q])
        prev=k;k,=[j for j in adjacent[q]if j!=prev];p=q
    if k or p!=first or len(seen)!=len(lines):return None,'notOneClosedContour'
    cross=[]
    for j,(_,i,k)in enumerate(ring):
        t=ring[(j+1)%len(ring)][2]
        u,v=ps[k][0]-ps[i][0],ps[k][1]-ps[i][1]
        x,y=ps[t][0]-ps[k][0],ps[t][1]-ps[k][1]
        cross.append(u*y-v*x)
    if min(map(abs,cross))<=1e-14 or (min(cross)<0<max(cross)):
        return None,'nonconvex'
    vertices={i for _,i,_ in ring}
    winding=1 if cross[0]>0 else -1
    for _,i,j in ring:
        x,y=ps[j][0]-ps[i][0],ps[j][1]-ps[i][1]
        if any(winding*(x*(ps[k][1]-ps[i][1])-y*(ps[k][0]-ps[i][0]))<=1e-14
               for k in vertices-{i,j}):
            return None,'notSingleConvexBoundary'
    # The edge cycles orient the material to the left in the saved plane.
    area=sum(ps[i][0]*ps[j][1]-ps[i][1]*ps[j][0]for _,i,j in ring)
    return (ps,lines,ring,area),None

def pack(p):
    val=struct.pack('<f',p)
    return struct.unpack('<I',val)[0]

def main(root,maps,pred):
    W=defaultdict(list)
    for r in json.load(open(pred))['rows']:W[tuple(r[:2])].append(r)
    C=Counter();out=[]
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version']
        if not any(d==h for d,i in W):continue
        keywordStream=next(s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB'))
        K,_=keyword(keywordStream)
        for s in f['streams']:
            i,b=s['id'],s['data'];Q=W.pop((h,i),())
            if not Q:continue
            F=sorted((p,n,K[n,x])for p,_,n,x in candidates(b,features_tag(b))if(n,x)in K)
            try:
                A=list(arrays(b,c));V,_=recover(b,c,A)
            except BAD:
                C['unreadableArray']+=len(Q);continue
            G=A+[a[0]for a in V]
            for r in Q:
                _,_,_,at,v,owner,child,mode,rev,form,p,O,N,levels=r
                C['sourceExtrusions']+=1
                q=[k for k,(p0,f,t)in enumerate(F)if f==child and t=='Sketch']
                if len(q)!=1 or q[0]+1>=len(F):C['noUniqueChild']+=1;continue
                j=q[0];a,z=F[j][0],F[j+1][0]
                found={g[0]:g for g in G if a<=g[0]<g[1]<=z and (g[3]or g[4])}
                if len(found)!=1:C['notOneFullArray']+=1;continue
                rail,why=geometry(b,next(iter(found.values())))
                if why:C[why]+=1;continue
                ps,lines,ring,area=rail
                if form=='referencePose': _,_,_,_,_,R,T,*_=pose(b,p,c)
                else: _,_,_,R,*_=face_pose(b,p)
                X=R[0::3];Y=R[1::3];Z=R[2::3]
                det=X[0]*(Y[1]*Z[2]-Y[2]*Z[1])-X[1]*(Y[0]*Z[2]-Y[2]*Z[0])+X[2]*(Y[0]*Z[1]-Y[1]*Z[0])
                if abs(abs(det)-1)>1e-12:C['notProperFrame']+=1;continue
                near,far=levels if mode==6 else (0,levels[0]if rev else levels[1])
                def lift(q,d):
                    u,v=ps[q]
                    return [((O[k]+X[k]*u)+Y[k]*v)+N[k]*d for k in range(3)]
                def build(e,n,f):
                    key,offset,i,j=e
                    V=[lift(i,n),lift(j,n),lift(j,f),lift(i,f)]
                    direction=forward[key]
                    if direction!=(f>n):V=[V[1],V[0],V[3],V[2]]
                    return [pack(x)for index in (2,3,1,1,3,0)for x in V[index]]
                forward={lines[k][0]: (i==lines[k][2])==(area*det>0)for k,i,j in ring}
                quads=[[key,offset,build(e,near,far),build(e,near+1e-6,far+1e-6)]
                       for e in lines for key,offset,_,_ in [e]]
                C['admittedContours']+=1;C['admittedSideQuads']+=len(quads)
                out.append([h,i,c,owner,child,mode,rev,form,len(quads),quads])
    assert not W
    print(json.dumps(dict(counts=C,rows=sorted(out)),sort_keys=True,indent=1))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
