"""Check distinct rounded axial candidates without changing the stored axis."""
from collections import Counter
from fractions import Fraction as Q
from math import inf,isfinite,nextafter
from pathlib import Path
import json,struct,sys

r=Path(sys.argv[1])/'EXP1791/check.py';s=r.read_text()
ns={};exec(compile(s[:s.index('def test(')],str(r),'exec'),ns)
cross,dot,minus,sqrt_bin=[ns[k] for k in ('cross','dot','minus','sqrt_bin')]
def floats(raw):
    assert len(raw)%8==0
    b=[q[0] for q in struct.iter_unpack('>d',raw)]
    return tuple(Q(x) if isfinite(x) and x!=-3.14158e13 else None for x in b)
def word(s):
    a=bytes.fromhex(s['word']);assert len(a)==s['end']-s['at']
    return a
def interval(v,bs):
    p=[v/x for x in bs];return min(p),max(p)
def positive_cell(w,lo,hi):
    if len(w)!=8:return False
    x,=struct.unpack('>d',w)
    if not isfinite(x) or x==0 or x==-3.14158e13:return False
    a,b=nextafter(x,-inf),nextafter(x,inf)
    if not isfinite(a) or not isfinite(b):return False
    a,b=(Q(a)+Q(x))/2,(Q(b)+Q(x))/2
    return a<lo<=hi<b
C=Counter(); matches=[]; families=Counter()
for f in json.load(sys.stdin):
    dct={q['index']:q for q in f['C']}
    for d in f['data']:
        if d['type']!=4:continue
        i=d['refs'];assert len(i)==1 and i[0][0::2]==['INTERSECTION','intersection_data']
        c=dct[i[0][1]];ch=c['chart'];n=ch['n']
        uv=word(d['values']);xyz=word(ch['position'])
        assert len(xyz)==24*n and n==ch['chartCount'] and ch['parsedXYZMatches']
        if len(uv)!=32*n:continue
        for j,u in enumerate(c['surfaces']):
            kind=u['kind']
            if kind not in ('CYLINDER','CONE'):continue
            vals=[floats(word(u['raw'][k])) for k in ('pvec','axis','x_axis')]
            assert all(len(q)==3 for q in vals)
            assert all(v is not None for x in vals for v in x)
            o,A,X=vals
            A2=dot(A,A)
            assert A2>0
            if A2==1:continue
            Y=cross(A,X);Z=cross(X,Y);det=dot(A,Z)
            if det==0: C['unsupportedFrame']+=n;continue
            assert det>0
            c190,c250=sqrt_bin(A2,190),sqrt_bin(A2,250)
            for i0 in range(n):
                W=minus(floats(xyz[i0*24:(i0+1)*24]),o)
                f0=dot(W,A); f1=interval(f0,c190); f2=dot(W,Z)/det
                uv0=uv[i0*32:(i0+1)*32]
                k=j*2+1;a=i0*32+8*k; w=uv[a:a+8]
                options=[(f0,f0),f1,(f2,f2)]
                good=[l for l,(lo,hi) in enumerate(options) if positive_cell(w,lo,hi)]
                C['axialRows']+=1
                assert (1 in good)==positive_cell(w,*interval(f0,c250))
                if not good:continue
                if any(positive_cell(uv0[t:t+8],*options[l]) for t in range(0,32,8) if t//8!=k for l in range(3)):
                    C['wrongColumnAlsoMatches']+=1;continue
                if any(positive_cell(w,-options[l][1],-options[l][0]) for l in range(3)):
                    C['oppositeSignAlsoMatches']+=1;continue
                dx=[h for h in (-4,-2,2,4) if 0<=a+h and a+h+8<=len(uv)]
                bad=any(positive_cell(uv[a+h:a+h+8],*options[l]) for l in range(3) for h in dx)
                bad|=any(positive_cell(w[::-1],*options[l]) for l in range(3))
                if bad:C['displacedOrEndianAlsoMatches']+=1;continue
                C['scopedPositiveRows']+=1
                C['shiftTrials']+=len(dx)*3;C['endianTrials']+=3
                families[tuple(good),kind]+=1
                matches.append([f['h'],f['stream'],f['frame'],f['code'],c['index'],j,i0,k,d['values']['at']+a,good,kind])
print(json.dumps(dict(counts=dict(C),families=[[*k,n] for k,n in sorted(families.items())],rows=matches),
    sort_keys=True,separators=(',',':')))

