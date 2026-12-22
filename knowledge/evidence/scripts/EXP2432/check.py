from fractions import Fraction as F
from collections import Counter
from pathlib import Path
import hashlib,json,struct,sys
S=Path(sys.argv[1]); p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
def words(x):return [F(a[0]) for a in struct.iter_unpack('>d',bytes.fromhex(x))]
def state(q,t):return sign(q-t*t)
def power(q):
    k=q.numerator.bit_length()-q.denominator.bit_length()
    return k-int(q<F(2)**k)
def incidence(kind,A,P,word):
    if not A:return None
    O=words(A['pvec']);D=words(A['normal' if kind=='PLANE' else 'axis']);X=sub(P,O)
    if not sq(D):return None
    T=words(word['bits'])[0] if word['kind']=='positive' else None
    if kind=='PLANE':
        a=dot(X,D);d=a*a/sq(D)
        return dict(sign=sign(a),squaredMetresExponent=power(d) if d else None,vsNativeVertexWord=state(d,T) if T is not None else None)
    R,=words(A['radius'])
    if R<=0 or sq(D)!=1:return None
    q=sq(X)-dot(X,D)**2
    if T is None: c=None
    else:
        a=q+R*R-T*T;c=-1 if a<0 else sign(a*a-4*q*R*R)
    return dict(sign=sign(q-R*R),vsNativeVertexWord=c)

r=json.load(sys.stdin); assert len(r)==2
old=json.load(open(S/'EXP1894/final.json'))
out=[]
for z in r:
    h=z['h']
    assert z['code']==3400 and len(z['edges'])==8
    frame=z['expandedDigest']
    known=[a for a in old if a.get('h')==h]
    assert len(known)==1 and frame in json.dumps(known[0])
    data=[]
    for edge,body,offset,uses in z['edges']:
        if edge in (1249,1306,1347):continue
        assert len(uses)==2 and body==2
        a,b=(u[-1] for u in uses)
        assert a and b and a['v']==b['v'][::-1] and a['point']==b['point'][::-1]
        rows=[]
        for u in uses:
            v=u[-1];kind=u[6]
            H=v['host']; pf=words(H['normal']); px=words(H['x_axis'])
            rows.append(dict(rawFrameGuards=[sq(pf)==1,sq(px)==1,dot(pf,px)==0],fin=u[0],face=u[4],support=u[5],kind=kind,vertices=v['v'],
              rawFinVsOwnSupport=[incidence(kind,v['host'],words(x),w) for x,w in zip(v['point'],v['precision'][2:4],strict=True)],
              rawSavedTrimVsOwnSupport=[incidence(kind,H,words(x),{'kind':'not a vertex'}) for x in v['trim']],
              rawTrimMatchesAnyActualFIN=sum(x==y for x in v['trim'] for y in v['point']),
              rawTrimPointBitCopies=[v['trim']==v['point'],v['trim']==v['point'][::-1]],
              savedParameterWordWidth=[len(x)//2 for x in v['storedTrimParameters']],
              nativePrecision=v['precision']))
        data.append(dict(edge=edge,uses=rows,literalInputDigest=hashlib.sha256(json.dumps([a,b],sort_keys=True).encode()).hexdigest()))
    out.append(dict(h=h,frame=frame,rows=data))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
