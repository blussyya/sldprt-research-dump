"""Check exact affine chart readings without presuming normalized saved axes."""
from collections import Counter
from fractions import Fraction as F
import json
import math
from struct import unpack
import sys

counts=Counter()
old={}
import lzma
with lzma.open(sys.argv[1],'rb') as p:
    for f in json.load(p)['frames']:
        old[f['h'],f['stream'],f['frame']]={(a,z) for a,z,_ in f['candidateSpans']}


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def words(a):
    data=bytes.fromhex(a['word'])
    assert len(data)==a['end']-a['at'] and len(data)%8==0
    x=unpack('>'+str(len(data)//8)+'d',data)
    assert all(math.isfinite(v) for v in x)
    return [None if v==-3.14158e13 else F(v) for v in x]


def triples(v):
    assert len(v)%3==0 and all(x is not None for x in v)
    return [tuple(v[a:a+3]) for a in range(0,len(v),3)]


def orient(surface):
    v=surface['values']
    o=tuple(F(x)for x in v.get('pvec',v.get('centre')))
    a=tuple(F(x)for x in v.get('normal',v.get('axis')))
    x=tuple(F(x)for x in v['x_axis'])
    y=cross(a,x)
    return o,a,x,y

rows=[]
for f in json.load(sys.stdin):
    k=f['h'],f['stream'],f['frame']; prior=old[k]
    assert f['streamDigest'] and f['expandedDigest']
    cr={r['index']:r for r in f['C']}
    for r in f['data']:
        j=r['refs'][0][1]; assert r['refs']==[['INTERSECTION',j,'intersection_data']]
        c=cr[j]; z=c['chart']; v=r['values']; pts=triples(words(z['position'])); d=words(v)
        ct=2 if r['type']==3 else 4
        tail=len(d)//ct-len(pts)
        for i, surface in enumerate(c['surfaces']):
            typ=surface['kind']
            if typ not in ('PLANE','CYLINDER','CONE'):continue
            if r['type']==3:continue
            o,a,x,y=orient(surface)
            norm=dot(a,a); affine=norm>0 and dot(x,x)>0 and dot(y,y)>0
            unit=norm==dot(x,x)==dot(y,y)==1 and dot(a,x)==0
            if not affine:continue
            check=[(m,p,False)for m,p in enumerate(pts)]
            if tail==1:
                p0,p1=triples(words(c['limits'][1]['position']))
                if p1==pts[-1]:
                    check.append((len(pts),p0,True))
            for m,p,ext in check:
                q=tuple(b-a for a,b in zip(o,p)); sl=d[m*ct:(m+1)*ct]; s,t=2*i,2*i+1
                u,w=sl[s],sl[t]
                if u is None or w is None:continue
                if ext:key=typ,'extra'
                elif unit:key=typ,'unit'
                else:key=typ,'nonUnit'
                counts[(*key,'samples')]+=1
                def fits(a,b):
                    return all(a*k+b*l==r for k,l,r in zip(x,y,q))
                if typ=='PLANE':
                    trials=[(h,j) for h in range(ct) for j in range(ct) if h!=j and sl[h] is not None and sl[j] is not None and fits(sl[h],sl[j])]
                    if (s,t) not in trials:continue
                    counts[(*key,'positive')]+=1
                    if u==0 or w==0 or trials!=[(s,t)]:continue
                    bases=[(v['at']+8*(m*ct+q),v['at']+8*(m*ct+q+1))for q in (s,t)]
                    new=[list(ab)for ab in bases if ab not in prior]
                    if not new:continue
                    counts[(*key,'newRows')]+=1
                    rows.append([*k,j,r['index'],z['index'],c['limits'][1]['index'] if ext else None,m,i,typ,'affinePair',new])
                else:
                    # Exact displacement along the literal axis is a separate
                    # stored projection check, not a full curved evaluation.
                    v0=dot(q,a)
                    vt=v0/norm
                    if w==0 or (w!=v0 and w!=vt):continue
                    vkind='rawAxisProjection' if w==v0 else 'literalAffineAxisCoefficient'
                    counts[(*key,vkind)]+=1
                    if any(sl[j]==w for j in range(ct) if j!=t):continue
                    z0=v['at']+8*(m*ct+t)
                    if (z0,z0+8) in prior:continue
                    assert surface['raw']
                    xraw=bytes.fromhex(v['word']); p0=z0-v['at']; full=xraw[p0:p0+8]
                    variants=[xraw[p0+s:p0+s+8]==full for s in (-4,-2,2,4)]
                    counts[(*key,'shiftedChecks')]+=len(variants)
                    counts[(*key,'shiftedMatches')]+=sum(variants)
                    counts[(*key,'oppositeEndian')]+=full[::-1]==full
                    assert not any(variants) and full[::-1]!=full
                    counts[(*key,'newRows')]+=1
                    rows.append([*k,j,r['index'],z['index'],c['limits'][1]['index'] if ext else None,m,i,typ,vkind,[[z0,z0+8]],surface['raw'],f['streamDigest'],f['expandedDigest'],v0==vt])
print(json.dumps(dict(counts=[[list(k),n]for k,n in sorted(counts.items())],rows=rows),sort_keys=True,separators=(',',':')))
