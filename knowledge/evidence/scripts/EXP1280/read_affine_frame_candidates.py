"""Find bounded affine candidates and test their independently indexed owners."""
from bisect import bisect_right
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,225)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from placements import planes,transpose

TYPES={'checkedCopiedName.nativeWord7','copiedNamingLink.savedSecond','parameterDisplayTail.emptyCString'}
UNIT=struct.pack('<d',1.0)
BAD=(AssertionError,IndexError,KeyError,UnicodeError,struct.error,ValueError)


def matrices(b,a,z):
    p=a+96
    while (q:=b.find(UNIT,p,z))>=0:
        p=q+1;m=q-96
        R=struct.unpack_from('<9d',b,m);t=struct.unpack_from('<3d',b,m+72)
        if not all(math.isfinite(x) and abs(x)<=100 for x in R+t):continue
        err=max(abs(sum(R[3*i+k]*R[3*j+k]for k in range(3))-(i==j))for i in range(3)for j in range(3))
        if err<=1e-12:
            yield (m,R,t,err)


def main(fixtures,maps,gaps,out):
    C=Counter();S=defaultdict(Counter);G=defaultdict(list);rows=[]
    for r in json.loads(lzma.decompress(gaps.read_bytes()))['rows']:
       h,c,i,f,a,z,x,y,_=r
       if f=='Config-N-ResolvedFeatures' and x in TYPES and y=='feature.name' and z-a>=104:G[h,i].append((a,z,x))
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version'];ss={s['name']:s for s in f['streams']}
        k=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        K={(int(q.get('id')),q.get('Name')):q.get('Type') or q.tag for q in xml(k) if q.get('id') and q.get('Name')}
        for s in f['streams']:
            b,i=s['data'],s['id'];want=G.pop((h,i),())
            if not want:continue
            try:N=[(a,j,K[j,n]) for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in K]
            except BAD:continue
            try:L=planes(ss[s['name'].replace('-ResolvedFeatures','-LWDATA')],c)
            except BAD:L={}
            A=[r[0] for r in N]
            for a,z,x in want:
                j=bisect_right(A,a)-1
                owner=N[j][1:] if j>=0 else (-1,'NoEarlierFeature'); after=N[j+1][1:] if j+1<len(N) else (-1,'NoFollowingFeature')
                M=list(matrices(b,a,z));C['gaps']+=1;C['candidateMatrices']+=len(M)
                if not M:continue
                C['gapsWithMatrix']+=1; u=S[x+':'+owner[1]];u['gaps']+=1
                for p,R,t,err in M:
                    near={i for i,(O,H,F,T)in L.items()if math.dist(R,F)<=1e-12 and math.dist(t,T)<=1e-12}
                    rot_only={i for i,(O,H,F,T)in L.items()if math.dist(R,F)<=1e-12}
                    direct=owner[0] in near;following=after[0] in near
                    C['containsPlaneOwner']+=owner[0] in L;C['ownerMatches']+=direct;C['nextMatches']+=following;C['anyPlaneMatches']+=bool(near)
                    noncard=any(1e-9<abs(x)<1-1e-9 for x in R);u['noncard']+=noncard
                    u['ownerMatches']+=direct;u['nextMatches']+=following;u['otherPlaneMatches']+=len(near-{owner[0],after[0]})
                    u['offset'+str(p-a)]+=1
                    rows.append(dict(file=h,code=c,stream=i,at=p,left=a,end=z,tag=x,owner=owner,next=after,
                                     exactOwner=direct,exactNext=following,planeCandidates=len(near),rotations=len(rot_only),
                                     noncardinal=noncard,nonzeroTranslation=math.hypot(*t)>1e-12))
    assert not G
    out.write_text(json.dumps(dict(counts=C,summary=S,rows=rows),separators=(',',':'))+'\n')
    print(C);print(*sorted(S.items(),key=lambda p:-p[1]['gaps'])[:20],sep='\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
