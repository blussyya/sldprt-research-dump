from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys

S=Path(sys.argv[1]).resolve()
E=S/'EXP2079/exact.py'
src=E.read_text()
exec(compile(src[:src.index('ref={}')] + src[src.index('ctx={}'):src.index('out=[]')],str(E),'exec'))
prior={(tuple(r['key']),r['curve']):r for r in json.load(open(S/'EXP2084/proof.json'))['results']if 'refused' in r}
assert len(prior)==68
ref={}
for f in json.load(lzma.open(S/'EXP1689/proof.json.xz'))['frames']:
    for r in f['records']:
        k=(tuple(f[x] for x in ('h','stream','frame')),r['curve'])
        if k in prior:ref[k]=(f,r)
assert ref.keys()==prior.keys()

def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))

def read_B(r):
    A,C=surface(r)
    # Permit the exact original interval only, not the extended-only corner.
    return [(K,p,n,O,O)for K,p,n,O,E in A],C

def exactvec(h):
    return tuple(map(dec,struct.unpack('>'+str(len(h)//8)+'d',h)))

def used_plane(A,O,v):
    return dot(A,tuple(x-y for x,y in zip(v,O,strict=True)))==0

def xyzcells(v,b):
    return tuple(cell(x,bool(b[8*k]&128))for k,x in enumerate(v))

def role(q,uv,xyz,boxes,plane,checked=False):
    try:v=eval3(q,uv,checked)
    except (AssertionError,ZeroDivisionError,ValueError):
        return ['splineConditionRefused',False]
    return [result(v,xyz,boxes), v is not None and used_plane(*plane,v)]

def count_class(R,c):
    for axis in R:
        c[axis]+=1

def pass_joint(answer):return answer[1] and answer[0] in ('literalExact','strictXYZCell')

def uvPlaneBox(B,uv,cells,O,A,v):
    axes=B[0]
    ids=[min(n-1,max(d,bisect_right(K,x)-1))for (K,d,n,*_),x in zip(axes,uv,strict=True)]
    if not all(len(P)==2 and max(K[i],P[0])<=a<=b<=min(K[i+1],P[1])
              for (K,d,n,P,E),i,(a,b) in zip(axes,ids,cells,strict=True)):
        return 'crossesGuard'
    d0=slope_bounds((tuple(axes),B[1]),*ids)
    bnd=[sum(abs(z)*c for z,c in zip(A,w,strict=True)) for w in d0]
    span=[max(x-a,b-x)for (a,b),x in zip(cells,uv,strict=True)]
    r=dot(A,tuple(x-y for x,y in zip(v,O,strict=True)))
    return 'excluded' if abs(r)>dot(span,bnd) else 'notExcluded'

def xyzPlaneBox(x,O,A):
    bounds=[sorted((s*w,t*w)) for (s,t),w in zip(x,A,strict=True)]
    c=dot(O,A)
    l,r=map(sum,zip(*bounds))
    return not l<=c<=r

out=[];tot=Counter()
for f in json.load(sys.stdin):
    key=tuple(f[k]for k in ('h','stream','frame'))
    all_spline={r['surface']:r for r in f.get('rows',[])}
    found={}
    for r in f.get('rows',[]):
        if (key,r['curve']) not in prior: continue
        Q,C0=ref[key,r['curve']]
        P=prior.pop((key,r['curve']))
        assert P['expandedDigest']==f['expandedDigest']==Q['expandedDigest'] and P['streamDigest']==f['streamDigest']==Q['streamDigest']
        assert (r['support'],r['chart'],r['id'],r['count'],r['data'][:2],r['xyz'][:2])==(C0['surfaceOrder'],C0['chart'],C0['data'],C0['sampleCount'],C0['dataRange'],C0['positionRange'])
        assert C0['uvType']==4 and C0['extraTupleCount']==0 and r['support'][0][1]=='PLANE' and r['support'][1][1]=='B_SURFACE'
        B=read_B(r)
        assert r['dim']==len(B[1][0]) or r['dim']==3 and len(B[1][0])==4
        assert not any(q['periodic']for q in r['axes'])
        assert tuple((a[1],a[2])for a in B[0])==((3,4),(2,3))
        O,A=map(words,r['plane']);assert any(A)
        H=bytes.fromhex(r['data'][2]);X=bytes.fromhex(r['xyz'][2])
        ends={}
        for i,(k,typ,span) in enumerate(r['limits']):
            if typ!='L':continue
            b=bytes.fromhex(span[2]);assert len(b)==24
            hits=[j for j in range(r['count'])if X[24*j:24*j+24]==b]
            bound=[i,k,typ,0,hits]
            assert bound in C0['limitWitnesses']
            if hits:ends[str(k)]=hits
        total=[];sums=Counter()
        Q=dict(key=key,curve=r['curve'],support=r['support'],spline=r['surface'],face=r['face'],
           data=r['id'],chart=r['chart'],chartCount=r['count'],dataRange=r['data'][:2],xyzRange=r['xyz'][:2],
           streamDigest=f['streamDigest'],expandedDigest=f['expandedDigest'],typedLimitEchoes=ends,rows=total)
        out.append(Q)
        for j,(w,x0) in enumerate(zip(struct.iter_unpack('>4d',H),struct.iter_unpack('>3d',X),strict=True)):
            a=r['data'][0]+32*j+16
            offset=32*j+16
            co=[all(x in L[key]for x in range(a+8*k,a+8*k+8))for k in (0,1)]
            if not any(co):continue
            try:uv=tuple(map(dec,w[2:]));xyz=tuple(map(dec,x0))
            except AssertionError:
                sums['nonfiniteOrNull']+=1
                total.append([j,a,co,'nonfiniteOrNull'])
                continue
            boxes=xyzcells(x0,X[24*j:24*j+24])
            hit=role(B,uv,xyz,boxes,(A,O),True)
            broad=None
            if hit[0]!='domainRefused':
                value=eval3(B,uv)
                if value is not None:
                    pairs=xyzcells(w[2:],H[offset:offset+16])
                    Ux=excluded(B,uv,pairs,boxes,value)
                    Up=uvPlaneBox(B,uv,pairs,O,A,value)
                    Xp=xyzPlaneBox(boxes,O,A)
                    broad=[Ux,Up,Xp]
                    sums['wholeUVXYZexcluded']+=Ux
                    sums['wholeUVPlane:'+Up]+=1
                    sums['wholeXYZPlaneExcluded']+=Xp
                    sums['oneJointExclusion']+=Ux or Up=='excluded' or Xp
            if any(j in e for e in ends.values()):
                sums['typedLimitRows']+=1
                sums['typedLimit:'+hit[0]]+=1
                if broad:sums['typedLimitJointExclusion']+=broad[0] or broad[1]=='excluded' or broad[2]
            sums[hit[0]]+=1
            sums['exactPeerPlane']+=hit[1]
            sums['joint']+=pass_joint(hit)
            sums['savedXYZOnPlane']+=used_plane(A,O,xyz)
            ctrl=[['swap',role(B,uv[::-1],xyz,boxes,(A,O))]]
            for label,at in [('otherSupport',32*j)]+[(d,offset+d)for d in (-4,-2,2,4)if 0<=offset+d<=len(H)-16]:
               try:
                   u1=exactvec(H[at:at+16])
                   ctrl.append([label,role(B,u1,xyz,boxes,(A,O))])
               except AssertionError:
                   ctrl.append([label,['nonfiniteOrNull',False]])
            if pass_joint(hit):
                ctl=[]
                for g,w0 in sorted(all_spline.items()):
                    if g==r['surface'] or any(q['periodic']for q in w0['axes']):continue
                    if g not in found:found[g]=read_B(w0)
                    w1=found[g]
                    ctl.append([g,role(w1,uv,xyz,boxes,(A,O))])
                alt={'supportTests':len(ctl),'jointPeers':[i for i,v in ctl if pass_joint(v)]}
            else:alt=None
            total.append([j,a,co,hit,ctrl,alt,broad])
        Q['counts']=sums
        tot.update(sums)
assert not prior and len(out)==68
print(json.dumps(dict(cases=out,counts=tot),sort_keys=True,separators=(',',':')))
