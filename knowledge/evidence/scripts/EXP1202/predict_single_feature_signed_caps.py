"""Predict cap levels from the indexed child sketch and a checked end spec."""
from bisect import bisect_left
from collections import Counter,defaultdict
import json,math,re,struct,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,192,195,203,225,226,330,458,593)]
from arrays import arrays,inputs
from feature_nodes import candidates,features_tag,xml
from end_condition_candidates import OTHER_FEATURES,profile_poses
from placements import close,planes,pose
from face_poses import FACE,pose as face_pose

BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error,StopIteration)
D=struct.Struct('<d')
SHIFT=(-4,-2,2,4)

def option(b,start,stop,code,lw):
    picked=[]
    controls=0
    for m in re.compile(re.escape(FACE)).finditer(b,start,stop):
        p=m.end()
        try: O,N,_,R,_,V,z=face_pose(b,p)
        except BAD:continue
        if z>stop or math.dist(N,R[2::3])>1e-12:continue
        T=tuple(-sum(O[k]*R[k*3+j]for k in range(3))for j in range(3))
        if math.dist(T,V)>1e-12:continue
        picked.append(('literalFace',p,O,N))
        for d in SHIFT:
            try:
                control=face_pose(b,p+d)
                controls+=math.dist(control[0],O)<=1e-9 and math.dist(control[1],N)<=1e-12
            except BAD:pass
    if not picked:
        for p,z,key,_ in profile_poses(b,start,stop,code,lw,Counter(),0):
            try:
                _,_,_,_,_,R,T,*_=pose(b,p,code)
            except BAD:continue
            O=tuple(-sum(R[k*3+j]*T[j]for j in range(3))for k in range(3));N=R[2::3]
            if not close(O,lw[key][0])or not close(N,lw[key][1]):continue
            picked.append(('referencePose',p,O,N))
    if not picked:return None,controls
    a=picked[0]
    if any(math.dist(x[2],a[2])>1e-12 or math.dist(x[3],a[3])>1e-12 for x in picked[1:]):return None,controls
    return a,controls

def main(root,maps,path):
    W=defaultdict(list)
    for r in json.load(open(path))['rows']:
        if r[8]=='Extrusion' and r[10][0]==1 and r[10][3] in (0,6) and r[10][4]==0 and r[11]:
            W[r[0],r[1]].append(r)
    counts=Counter();out=[]
    for f in inputs(root,maps):
        h=f['sha'][:8];c=f['version']
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if K is None:continue
        named={(int(j.get('id')),j.get('Name')):(j.tag,j.get('DissectableChildren')) for j in xml(K)
               if (j.get('id')or'').isdecimal()and j.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            Q=W.pop((h,i),())
            if not Q:continue
            F=sorted((a,k,*named[k,n])for a,_,k,n in candidates(b,features_tag(b))if(k,n)in named)
            at=[a for a,*_ in F]
            L=next((l for l in f['streams']if l['name']==s['name'].replace('-ResolvedFeatures','-LWDATA')),None)
            try: lw=planes(L,c)if L else {}
            except BAD:lw={}
            for r in Q:
                counts['literalBaseline']+=1
                loc=r[4];j=bisect_left(at,loc)-1
                if j<0:continue
                start,owner,k,child=F[j]
                if owner!=r[7]:
                    counts['olderFeatureNotOwner']+=1;continue
                if sum(t=='Extrusion' for _,_,t,_ in F)!=1 or any(t in OTHER_FEATURES for _,_,t,_ in F):
                    counts['notIsolatedExtrusion']+=1;continue
                try: arr=list(arrays(b,c))
                except BAD:
                    counts['invalidProfileArrays']+=1;continue
                profile_ranges=[(at[k],at[k+1],n)for k,(_,n,t,_)in enumerate(F[:j])
                                if t=='Sketch' and k+1<len(at)]
                choices=[(a,z,n)for a,z,n in profile_ranges
                         if any(a<=x[0]<x[1]<=z and (x[3] or x[4])for x in arr)]
                if len(choices)!=1:
                    counts['notOneNonemptySketch']+=1;continue
                counts['oneNonemptySketchBeforeIsolatedExtrusion']+=1
                start,stop,child=choices[0]
                spec,controls=option(b,start,stop,c,lw)
                counts['shiftedFacePose']+=controls
                if not spec:continue
                kind,p0,O,N=spec
                counts['oneSketchFrame']+=1;counts[kind]+=1
                raw=D.unpack_from(b,r[6])[0];reverse,mode=r[10][2:4]
                levels=[-raw/2,raw/2]if mode==6 else sorted((0,(-1 if reverse else 1)*raw))
                out.append([h,i,c,r[3],r[6],owner,child,mode,reverse,kind,p0,O,N,levels])
    assert not W
    print(json.dumps(dict(counts=counts,rows=sorted(out)),sort_keys=True,indent=1))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
