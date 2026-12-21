from collections import Counter
from pathlib import Path
import sys
import json
root=Path(sys.argv[1])
src=(root/'EXP1745/check.py').read_text().split('\nprior=')[0]
exec(compile(src,'<exact-spline-guards>','exec'))
src=(Path(__file__).with_name('projection.inc')).read_text().split('\nresult=')[0]
exec(compile(src,'<exact-projection>','exec'))

def raw(a):return bits([a['at'],a['end'],a['word']])
C=Counter(); refusal=Counter(); by_code=Counter(); rows=[]; records=[]; visited=set(); roles=Counter(); scope=Counter(); kinds=Counter(); compact=Counter(); cross=[]; bodies=Counter()
for f in json.load(sys.stdin):
    g=f['scope']
    scope['frames']+=1
    scope['frames:'+f['source']]+=1
    scope['framesWithDirectB_SURFACE']+=bool(g['withDirectSpline'])
    scope['framesContainingB_SURFACE']+=g['bSplineSurfaces']>0
    for k in ('bSplineSurfaces','intersections','unresolved'):scope[k]+=g[k]
    kinds.update(g['supports']);compact.update(g['compactSupports']);bodies.update(g['bodyTypes'])
    if g['withDirectSpline']:
        cross.append([f['h'],f['config'],f['code'],f['streamDigest'],f['expandedDigest'],g['withDirectSpline']])
    d,shapes={x['refs'][0][1]:x for x in f['data']},dict(f['shapes'])
    for c in f['C']:
        D=d[c['index']]
        for slot,s in enumerate(c['surfaces']):
            if s['kind']!='B_SURFACE':continue
            key=(f['h'],f['config'],f['streamDigest'],f['expandedDigest'],f['source'],f['frame'],c['index'],s['index'],D['index'],c['chart']['index'],slot)
            code=f['code']; n=c['chart']['n']
            C['bsplineSlots']+=1; C['bsplineRows']+=n; by_code[code]+=1
            C['bsplineRecords']+=int(key[:7] not in visited);visited.add(key[:7])
            count=Counter()
            e,shape=make_shape(shapes[s['index']])
            if e: refusal[e]+=1; records.append([*key,code,n,e]); continue
            if D['type']!=4:refusal['notFourWords']+=1;records.append([*key,code,n,'notFourWords']);continue
            axes,values=shape
            candidates=[]
            for varying in (0,1):
                p,numv,k,_,_=axes[varying]
                if not (p==1 and numv==2 and k[0]==k[1]<k[2]==k[3]):continue
                count['clampedTwoControls']+=1
                if varying==0:
                    profile=(axes[::-1],tuple(values[i*axes[1][1]+j] for j in range(axes[1][1]) for i in range(axes[0][1])))
                else:profile=shape
                q=profile[1]
                pairs=list(zip(q[::2],q[1::2]))
                if any(a[3]!=b[3] for a,b in pairs):count['pairedWeightsDiffer']+=1;continue
                delta=[tuple((y-x)/a[3] for x,y in zip(a[:3],b[:3])) for a,b in pairs]
                if not any(delta[0]) or any(x!=delta[0] for x in delta):
                    count['translationCoefficientsDifferOrZero']+=1;continue
                count['exactTranslation']+=1
                P=projection(profile)
                if P is None or P[0]!='parallel':
                    count['noParallelProfileProjection']+=1;continue
                candidates.append((varying,P))
            roles.update(count)
            if not candidates:
                k='noParallelTranslation' if count['clampedTwoControls'] else 'noClampedTwoControlAxis'
                refusal[k]+=1;records.append([*key,code,n,k,dict(count)]);continue
            records.append([*key,code,n,'parallelTranslation',dict(count)])
            rawuv=raw(D['values']); xyz=raw(c['chart']['position']); at=D['values']['at']
            companion=bytes.fromhex(D['values']['word'])
            assert len(rawuv) in (4*n,4*(n+1)) and len(xyz)==3*n
            for vax,(_,a,trans,w,lo,hi) in candidates:
                C['admittedAxisSlots']+=1
                for j in range(n):
                    k=4*j+2*slot
                    inputs=tuple(map(num,rawuv[k:k+2])); point=tuple(map(num,xyz[3*j:3*j+3]))
                    if any(x is None for x in (*inputs,*point)) or any(locate(axis,x) is None for axis,x in zip(axes,inputs)):
                        C['centreOrPointRefused']+=1;continue
                    lam=dot(minus(point,a),w)/dot(trans,w); proj=lo+(hi-lo)*lam
                    p=8*(k+vax); bb=rawuv[k+vax]
                    matches=lambda x,word: num(word) is not None and rounding_cell(x,word)
                    result='exact' if proj==inputs[vax] else 'rounded' if matches(proj,bb) else 'miss'
                    other={'oppositeAxis':rawuv[k+1-vax], 'otherSupport0':rawuv[4*j+2*(1-slot)], 'otherSupport1':rawuv[4*j+2*(1-slot)+1]}
                    for sh in (-8,-4,-2,2,4,8):
                        if 0<=p+sh<=32*n-8:other[str(sh)]=companion[p+sh:p+sh+8]
                    rows.append([*key,code,vax,j,at+p,c['chart']['position']['at']+24*j,result,
                                 sorted(k for k,v in other.items() if matches(proj,v)),
                                 matches(hi-(hi-lo)*lam,bb),locate(axes[vax],proj) is not None])
print(json.dumps(dict(scope=scope,bodyTypes=bodies,allSupportTypes=kinds,compactSupportTypes=compact,framesWithDirectB_SURFACE=sorted(cross),counts=C,refused=refusal,gridAxes=roles,byCode=by_code,records=sorted(records),rows=sorted(rows)),separators=(',',':'),sort_keys=True))
