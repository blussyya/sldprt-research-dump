"""Compare each anchored frame with an earlier typed pose in its indexed sketch."""
from collections import Counter,defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP1202'))
from predict_single_feature_signed_caps import BAD,inputs,xml,candidates,features_tag,planes,option,face_pose

def main(fixtures,maps,source,out):
    need=defaultdict(list)
    for r in json.load(source.open())['rows']:
        need[r['file'],r['stream']].append(r)
    counts=Counter()
    rows=[]
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        ks=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        K={(int(q.get('id')),q.get('Name')):q.tag for q in xml(ks) if q.get('id') and q.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            W=need.pop((h,i),None)
            if W is None:continue
            m={j:(a,z,K[j,n])for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in K}
            LW=next((q for q in f['streams'] if q['name'] == s['name'].replace('-ResolvedFeatures','-LWDATA')),None)
            try:L=planes(LW,c) if LW else {}
            except BAD:L={}
            for r in W:
                p=r['at'];ident=r['owner']
                counts['frame']+=1
                if ident not in m:continue
                a,z,kind=m[ident]
                counts['indexedSketch']+=kind=='Sketch'
                try: match,_=option(b,z,p-137,c,L)
                except BAD: continue
                if match is None:continue
                mode,w,earlier_o,earlier_n=match
                counts['withEarlierTyped']+=1;counts[mode]+=1
                O=struct.unpack_from('<3d',b,p-129);N=struct.unpack_from('<3d',b,p-105)
                v=struct.unpack_from('<12d',b,p)
                R,T=v[:9],v[9:]
                _,_,_,earlier_R,_,earlier_T,_=face_pose(b,w)
                rot_error=math.dist(R,earlier_R)
                trans_error=math.dist(T,earlier_T)
                counts['sameRotation']+=rot_error<=1e-12
                counts['sameTranslation']+=trans_error<=1e-9
                counts['sameTransform']+=rot_error<=1e-12 and trans_error<=1e-9
                tol=1e-9
                delta=tuple(x-y for x,y in zip(earlier_o,O))
                level=abs(sum(n*x for n,x in zip(N,delta)))
                same_n=math.dist(earlier_n,N)<=1e-12
                opp=math.dist(earlier_n,tuple(-x for x in N))<=1e-12
                counts['sameNormal']+=same_n
                counts['oppositeNormal']+=opp
                counts['samePlane']+=(same_n or opp) and level<=tol
                counts['sameDirectionSamePlane']+=same_n and level<=tol
                counts['sameAnchor']+=(same_n or opp) and math.dist(earlier_o,O)<=tol
                counts['subtractTranslationPlane']+=(same_n or opp) and abs(sum(n*(o-t)for n,o,t in zip(N,earlier_o,T)))<=tol
                rows.append([h,i,p,ident,mode,w,level,same_n,opp,math.dist(earlier_o,O),rot_error,trans_error])
    assert not need
    out.write_text(json.dumps(dict(counts=counts,rows=sorted(rows)),separators=(',',':'))+'\n')
    print(counts)
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
