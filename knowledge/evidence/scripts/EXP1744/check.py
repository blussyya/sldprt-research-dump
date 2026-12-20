"""Check compact chart words without treating binary64 rounding as geometry tolerance."""
from collections import Counter
from fractions import Fraction as Q
import json
import math
import struct
import sys

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))

def read(span, width):
    raw=bytes.fromhex(span['word'])
    assert len(raw)==span['end']-span['at'] and len(raw)%width==0
    return raw

def be(a):
    return struct.unpack('>d',a)[0]

def packed(a):
    return struct.pack('>d',a)

def bin_match(x, w):
    if len(w)!=8:
        return False
    g=be(w)
    if not math.isfinite(g) or g==-3.14158e13:
        return False
    if g==0:
        return packed(float(x))==w
    lo,hi=math.nextafter(g,-math.inf),math.nextafter(g,math.inf)
    if not math.isfinite(lo) or not math.isfinite(hi):
        return False
    a,b=(Q(lo)+Q(g))/2,(Q(g)+Q(hi))/2
    yes=a<x<b or (x in (a,b) and not w[-1]&1)
    assert yes==(packed(float(x))==w)
    return yes

def row(p):
    a=tuple(be(p[j:j+8]) for j in (0,8,16))
    assert all(math.isfinite(x) and x!=-3.14158e13 for x in a)
    return tuple(map(Q,a))

def axis(s):
    kind=s['kind']
    o,n,x=tuple(row(bytes.fromhex(s['raw'][k]['word'])) for k in ('pvec','normal' if kind=='PLANE' else 'axis','x_axis'))
    a=dot(n,n)==1
    nx=dot(x,x)==1 and dot(n,x)==0
    return o,n,x,cross(n,x),a,nx

def verify_support(s):
    kind=s['kind']
    if kind not in ('PLANE','CYLINDER','CONE'):
        return False
    fields=('pvec','normal' if kind=='PLANE' else 'axis','x_axis')
    for k in fields:
        assert len(s['raw'][k]['word'])==48
        b=bytes.fromhex(s['raw'][k]['word'])
        q=s['values'][k]
        assert tuple(map(float,q))==tuple(be(b[i:i+8]) for i in (0,8,16))
    return True

C=Counter()
FR=[]
for f in json.load(sys.stdin):
    by={c['index']:c for c in f['C']}
    claims=[]
    for d in f['data']:
        assert len(d['refs'])==1 and d['refs'][0][0::2]==['INTERSECTION','intersection_data']
        c=by[d['refs'][0][1]];ch=c['chart'];n=ch['n'];ty=d['type']
        assert ty in (3,4) and n==ch['chartCount'] and ch['parsedXYZMatches']
        uv=read(d['values'],8);xyz=read(ch['position'],24)
        width=2 if ty==3 else 4
        assert len(xyz)==24*n and len(uv)==8*width*(n+int(len(uv)==8*width*(n+1)))
        assert len(c['surfaces'])==2
        if ty==3:
            assert c['surfaces'][0]['kind']=='BLEND_BOUND' and c['surfaces'][1]['kind'] in ('CONE','CYLINDER')
        C['records']+=1
        for i,s in enumerate(c['surfaces']):
            kind=s['kind'];C['supportRows:'+kind]+=n
            if not verify_support(s):
                continue
            o,a,x,y,unit,ortho=axis(s)
            if not unit or (kind=='PLANE' and not ortho):
                continue
            off=2*i if width==4 else 0
            cols=((off,x,'u'),(off+1,y,'v')) if kind=='PLANE' else ((off+1,a,'axial'),)
            for j in range(n):
                pword=xyz[24*j:24*j+24];P=row(pword);D=tuple(v-w for v,w in zip(P,o))
                ws=[uv[8*(width*j+k):8*(width*j+k+1)] for k in range(width)]
                pred=f'{kind}:{i}'
                for k,v,name in cols:
                    key=f'{pred}:{name}'
                    estimate=dot(D,v);q=ws[k];g=be(q)
                    C['forwardTrial:'+key]+=1
                    if g==0 or not math.isfinite(g) or g==-3.14158e13:
                        continue
                    if not bin_match(estimate,q):
                        continue
                    if ws.count(q)!=1:
                        C['ambiguousWord:'+key]+=1
                        continue
                    if Q(g)==estimate:
                        C['literalExact:'+key]+=1
                        continue
                    C['roundedWord:'+key]+=1
                    j0=8*(width*j+k);st=d['values']['at']+j0
                    neg=bin_match(-estimate,q)
                    mirror=bin_match(estimate,q[::-1])
                    shifts=[delta for delta in (-4,-2,2,4) if 0<=j0+delta<=len(uv)-8]
                    wrong=[delta for delta in shifts if bin_match(estimate,uv[j0+delta:j0+delta+8])]
                    assert not neg and not mirror and not wrong
                    C['negativeSignTrial']+=1;C['oppositeEndianTrial']+=1;C['shiftedWordTrial']+=len(shifts)
                    claims.append([c['index'],ch['index'],d['index'],i,j,st,st+8,kind,name])
                if kind!='PLANE' or width!=4:
                    continue
                a0,a1=(be(q) for q in ws[off:off+2])
                if -3.14158e13 in (a0,a1) or not math.isfinite(a0) or not math.isfinite(a1):
                    continue
                C['reverseTrial:'+pred]+=1
                p=tuple(u+Q(a0)*v+Q(a1)*w for u,v,w in zip(o,x,y))
                if not all(bin_match(x,pword[n:n+8]) for x,n in zip(p,(0,8,16))):
                    continue
                if P==p:
                    C['literalReverse:'+pred]+=1
                    continue
                C['roundedReverse:'+pred]+=1
                j0=24*j;st=ch['position']['at']+j0
                shifts=[delta for delta in (-4,-2,2,4) if 0<=j0+delta<=len(xyz)-24]
                wrong=[delta for delta in shifts if all(bin_match(x,xyz[j0+delta+n:j0+delta+n+8]) for x,n in zip(p,(0,8,16)))]
                assert not wrong
                C['shiftedPositionTrial']+=len(shifts)
                claims.append([c['index'],ch['index'],d['index'],i,j,st,st+24,kind,'position'])
    FR.append({**{q:f[q] for q in ('h','code','config','stream','frame','streamDigest','expandedDigest','bytes')},'claims':sorted(claims)})
print(json.dumps({'counts':dict(sorted(C.items())), 'frames':FR},separators=(',',':')))
