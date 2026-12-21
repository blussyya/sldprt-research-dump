from collections import Counter
from fractions import Fraction as F
from math import nextafter,inf,isqrt,isfinite
from pathlib import Path
from struct import unpack
import json,lzma,sys

p=Path(sys.argv[3]);s=p.read_text(); exec(compile(s[:s.index('claimed={}')],str(p),'exec'))
def raw(x):
    b=bytes.fromhex(x['word'])
    assert len(b)==x['end']-x['at']
    return b
def pts(x):return [tuple(map(F,unpack('>ddd',x[i:i+24]))) for i in range(0,len(x),24)]
def interval(w):
    x=F(w);return (F(nextafter(w,-inf))+x)/2,(x+F(nextafter(w,inf)))/2
def dotf(x,y):return sum(a*b for a,b in zip(x,y))
def ratan(y,x,n):
    if y and x:return atan2(y,x,n)
    if y:return scl(pi(n),F(1,2) if y>0 else F(-1,2))
    if x>0:return (F(0),F(0))
    if x<0:return pi(n)  # the opposite branch is also tested through angle sign
    return None
def candidates(P,s,slot):
    kind=s['kind']
    if kind not in ('PLANE','CYLINDER','TORUS'):return 'unsupported',[]
    v=s['values']
    O,A,X=[tuple(map(F,v[k])) for k in [
      'centre' if kind=='TORUS' else 'pvec','normal' if kind=='PLANE' else 'axis','x_axis']]
    if dotf(A,A)!=1 or dotf(X,X)!=1 or dotf(A,X)!=0:return 'nonunit',[]
    Y=cross(A,X); d=tuple(p-o for p,o in zip(P,O))
    x,y,z=[dotf(d,u) for u in (X,Y,A)]
    a=[]
    def eq(role,j,v):a.append((slot,role,2*slot+j,1,0,(v,v)))
    def angles(role,j,r):
        if r:
            for sign in (1,-1):
                for turn in (-2,-1,0,1,2):
                    a.append((slot,role,2*slot+j,sign,turn,add(scl(r,sign),scl(pi(64),2*turn))))
    if kind=='PLANE':
        eq('planeU',0,x);eq('planeV',1,y)
    else:
        angles(kind.lower()+'U',0,ratan(y,x,64))
        if kind=='CYLINDER':
            eq('cylinderAxial',1,z)
        else:
            M,R=F(v['major_radius']),F(v['minor_radius'])
            if not M>R>0:return 'unsupported torus radii',[]
            q=x*x+y*y;S=1<<256;n=isqrt(q.numerator*S*S//q.denominator)
            lo,hi=F(n,S)-M,F(n+1,S)-M
            assert (lo+M)**2<=q<(hi+M)**2
            if z:
                # For fixed nonzero y, atan2(y,x) is continuous and monotone
                # in x even when the root enclosure straddles zero.
                e,f=ratan(z,lo,64),ratan(z,hi,64)
                angles('torusV',1,(min(e[0],f[0]),max(e[1],f[1])))
            elif q!=M*M:
                angles('torusV',1,ratan(F(0),F((q>M*M)-(q<M*M)),64))
    return 'guarded',a

def matches(P,ss,row,label,metrics):
    tests=[candidates(P,s,i) for i,s in enumerate(ss)]
    out=[]
    for status,records in tests:
        for slot,role,w,sign,turn,(a,b) in records:
            metrics[label+' candidate formulas']+=1
            for j,v in enumerate(row):
                if not isfinite(v) or v==-3.14158e13:continue
                if v==0:
                    if a==b==0:metrics[label+' zero candidates']+=1
                    continue
                metrics[label+' nonzero comparisons']+=1
                m,h=interval(v)
                if (a==b and float(a)==v) or m<a<=b<h:
                    out.append([slot,role,w,j,sign,turn,'exact' if a==b==F(v) else 'rounded'])
                elif not (b<m or h<a):
                    metrics[label+' unresolved cell overlap']+=1
    return [t[0] for t in tests],out

old=json.load(lzma.open(sys.argv[1]))
lim=json.load(lzma.open(sys.argv[2]))
[f]=json.load(sys.stdin)
ids=tuple(f[k] for k in ('h','stream','frame','expandedDigest','streamDigest'))
pref=next(r for r in old['frames'] if tuple(r[k] for k in ('h','stream','frame','expandedDigest','streamDigest'))==ids)
pl=next(r for r in lim['frames'] if tuple(r[k] for k in ('h','stream','frame','expandedDigest','streamDigest'))==ids)
assert pref['code']==pl['code']==f['code']==15000
rs={r['curve']:r for r in pref['records'] if r['extraTupleCount']}
ds={r['index']:r for r in f['data']}; ch=dict(f['charts'])
C=Counter();out=[]
for c in f['C']:
    r=rs.pop(c['index']);d=ds[r['data']]
    assert d['refs']==[['INTERSECTION',c['index'],'intersection_data']] and d['type']==r['uvType']==4
    z=c['chart'];n=z['n']; rows=pts(raw(z['position']));assert n==z['chartCount']==len(rows)==r['sampleCount'] and z['parsedXYZMatches']
    assert z['index']==r['chart'] and ch[z['index']]==[['INTERSECTION',c['index'],'chart']]
    assert r['surfaceOrder']==[[s['index'],s['kind']] for s in c['surfaces']]
    L=c['limits'][1]
    assert L['type']=='T' and L['n']==2 and len(raw(L['position']))==48
    q=pts(raw(L['position']));assert q[0] not in rows and [i for i,v in enumerate(rows) if v==q[1]]==[n-1]
    assert raw(L['position'])[24:]==raw(z['position'])[-24:]
    assert r['limitWitnesses'][-2:]==[[1,L['index'],'T',0,[]],[1,L['index'],'T',1,[n-1]]]
    wi={z[0]:z[1:] for z in pl['witnesses']}
    a0=L['position']['at']
    assert [c['index'],1,n-1,True] in wi[a0+24][0]
    pf=wi.get(a0,[[],[]])
    assert not pf[0]
    ep=c['endpoint']
    fin=[] if not ep else [r[0] for r in ep['refs'] if raw(r[3])==raw(L['position'])[:24]]
    assert len(fin)==len(pf[1]) and all(a[0]==c['index'] and a[1]==1 for a in pf[1])
    C['firstT with exact FIN copy']+=bool(fin)
    a=raw(d['values']);assert len(a)==32*(n+1)
    off=d['values']['at']+32*n
    assert off+32==d['values']['end'] and r['dataRange']==[d['values']['at'],off+32]
    tail=unpack('>dddd',a[-32:])
    C['companion null words']+=sum(v==-3.14158e13 for v in tail)
    C['companion zero words']+=sum(v==0 for v in tail)
    S,F0=matches(q[0],c['surfaces'],tail,'firstT',C)
    _,F1=matches(q[1],c['surfaces'],tail,'secondT',C)
    controls=[matches(p,c['surfaces'],tail,'chart',C)[1] for p in rows]
    C['firstT matches']+=len(F0);C['firstT ordered matches']+=sum(x[2]==x[3] for x in F0)
    C['secondT matches']+=len(F1);C['chart word matches']+=sum(map(len,controls))
    out.append({'intersection':c['index'],'chart':z['index'],'endLimit':L['index'],'data':d['index'],
                'extraOffsets':[off,off+32],'surfaces':r['surfaceOrder'],'frameGuards':S,
                'firstTExactFinCopies':fin,'firstTMatches':F0,'secondTMatches':F1,'chartControls':controls})
assert not rs and len(out)==6 and C['firstT with exact FIN copy']==4
print(json.dumps({'scope':ids,'counts':dict(C),'rows':out},separators=(',',':')))
