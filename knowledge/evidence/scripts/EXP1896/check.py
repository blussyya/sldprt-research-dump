import json,lzma,sys,struct
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
from math import isfinite,nextafter,inf
def raw(r):return bytes.fromhex(r['word'])
def rows(b,n):
    assert len(b)%n==0
    return [b[i:i+n] for i in range(0,len(b),n)]
def f(b):return struct.unpack('>d',b)[0]
def valid(b):return isfinite(f(b)) and f(b)!=0 and b!=bytes.fromhex('c2bc928f996e0000')

p=Path(sys.argv[4]);s=p.read_text(); ang={}
exec(compile(s[:s.index('claimed={}')],str(p),'exec'),ang)
def sq(v):return sum(a*a for a in v)
def dotf(x,y):return sum(a*b for a,b in zip(x,y))
def V(z):return tuple(Fraction(x) for x in z)
def diff(x,y):return tuple(a-b for a,b in zip(x,y))
def cell(w):
    t=Fraction(w)
    return (t+Fraction(nextafter(w,-inf)))/2,(t+Fraction(nextafter(w,inf)))/2
def near(lo,hi,w):
    a,b=cell(w)
    if a<lo<=hi<b:return 'strict-cell'
    return 'overlap' if a<=hi and lo<=b else 'excluded'
def sign(n):return (n>0)-(n<0)
def powbin(lo,hi):
    assert 0<lo<=hi
    e=lo.numerator.bit_length()-lo.denominator.bit_length()
    while Fraction(2)**e>lo:e-=1
    u=e+1
    while Fraction(2)**u<=hi:u+=1
    return [e,u]

[f0]=json.load(sys.stdin)
k=tuple(f0[x] for x in ('h','stream','frame','expandedDigest','streamDigest'))
manifest=next(r for r in json.load(lzma.open(sys.argv[1]))['frames'] if tuple(r[x] for x in ('h','stream','frame','expandedDigest','streamDigest'))==k)
base=json.load(open(sys.argv[3])); assert list(k)==base['scope']
info={r['curve']:r for r in manifest['records']}
d={r['index']:r for r in f0['data']}; C={r['index']:r for r in f0['C']}
curves={}
for c,r in info.items():
    z=C[c]; p=z['chart']; u=d[r['data']]
    assert u['refs']==[['INTERSECTION',c,'intersection_data']] and z['carriers'][0]==p['index']
    assert r['surfaceOrder']==[[s['index'],s['kind']] for s in z['surfaces']]
    assert r['dataRange']==[u['values']['at'],u['values']['end']]
    assert r['positionRange']==[p['position']['at'],p['position']['end']]
    X=rows(raw(p['position']),24); w=4 if u['type']==4 else 2
    Y=rows(raw(u['values']),w*8)
    assert len(X)==r['sampleCount'] and len(Y)==len(X)+r['extraTupleCount']
    curves[c]=(z,r,X,Y,u)
out=[]
for e in base['rows']:
    c=e['intersection']; z,r,X,Y,u=curves[c]; t=z['limits'][-1]
    T=rows(raw(t['position']),24); assert t['type']=='T' and t['index']==e['endLimit'] and len(T)==2
    assert T[0] not in X and T[1]==X[-1] and T[1] not in X[:-1]
    assert len(Y)==len(X)+1 and u['type']==4 and r['extraTupleCount']==1
    E=Y[-1]; W=rows(E,8); assert e['extraOffsets']==[u['values']['end']-32,u['values']['end']]
    a=Counter(); hits=[]
    def test(scope,q,j,v,k):
        if not valid(v) or not valid(W[j]):return
        a[scope+' comparisons']+=1
        if W[j]==v:a[scope+' equal']+=1;hits.append([scope,q,j,k])
    for q,(z2,r2,X2,Y2,u2) in curves.items():
        for i,(P,U) in enumerate(zip(X2,Y2)):
            for j,w in enumerate(W):
                s,jj=divmod(j,2)
                uid=r['surfaceOrder'][s][0]
                for col,v in enumerate(rows(U,8)):
                    s2,cc=divmod(col,2)
                    uid2=r2['surfaceOrder'][s2][0] if u2['type']==4 else r2['surfaceOrder'][1][0]
                    if q==c:
                        if j==col:test('own ordered '+('first' if i==0 else 'last' if i==len(X)-1 else 'interior'),[q,i],j,v,col)
                        else:test('own wrong column',[q,i],j,v,col)
                    elif uid==uid2:
                        typ='same raw ordered support' if jj==cc else 'same support wrong role'
                        test(typ,[q,i],j,v,col)
                        if P==T[0]:test('firstT exact chart point '+typ,[q,i],j,v,col)
                        if P==T[1]:test('secondT exact chart point '+typ,[q,i],j,v,col)
                    elif P in T:
                        test('other support exact chart point',[q,i],j,v,col)
            if q!=c and P==T[0]:a['other exact firstT XYZ rows']+=1
            if q!=c and P==T[1]:a['other exact secondT XYZ rows']+=1
    for j in range(4):
        for k0,v in enumerate(rows(raw(t['position']),8)):test('own LIMIT XYZ',c,j,v,k0)
        for i,U in enumerate(Y[:-1]):
            buf=raw(u['values'])
            for cut in (-4,-2,2,4):
                o=32*i+8*j+cut
                if 0<=o<=len(buf)-8:test('own shifted',i,j,buf[o:o+8],cut)
    for q,(z2,r2,X2,Y2,u2) in curves.items():
        if q==c or r2['extraTupleCount']!=1:continue
        for j in range(4):
            for j2,v in enumerate(rows(Y2[-1],8)):test('other final extra tuple',q,j,v,j2)
    met=[]
    for j,s in enumerate(z['surfaces']):
        kind=s['kind']; val=s['values']; w=f(W[2*j+1])
        first=V(map(f,rows(T[0],8)))
        second=V(map(f,rows(T[1],8)))
        if kind=='TORUS':
            O,A,X0=map(V,(val['centre'],val['axis'],val['x_axis']))
            R=Fraction(val['major_radius'])
            assert sq(A)==sq(X0)==1 and dotf(A,X0)==0
            D=diff(first,O); U=diff(second,O)
            aa=dotf(D,A)
            radial=sq(D)-aa*aa
            assert aa==0 and 0<radial<R*R and dotf(U,A)!=0
            lo,hi=ang['pi'](64)
            ap,bp=Fraction(w)+lo,Fraction(w)+hi
            assert bp<0 and near(-hi,-lo,w)=='excluded'
            met.append({'slot':j,'kind':kind,'firstT axial zero and inside major radius':True,
                        'secondT axial nonzero':True,'negativePi gap rad power-bin':powbin(-bp,-ap)})
        if kind=='CYLINDER':
            O,A=map(V,(val['pvec'],val['axis']))
            D=diff(first,O); U=diff(second,O); axis=next(i for i,x in enumerate(A) if abs(x)==1)
            dominant=D[axis]*A[axis]
            direct=dotf(D,A)
            r0,r1=near(dominant,dominant,w),near(direct,direct,w)
            assert Fraction(w)!=dominant!=direct and r0==r1=='excluded'
            met.append({'slot':j,'kind':kind,'firstT dominant component cell':r0,'firstT literal dot cell':r1,
                        'dominant gap m power-bin':powbin(abs(Fraction(w)-dominant),abs(Fraction(w)-dominant)),
                        'literal dot gap m power-bin':powbin(abs(Fraction(w)-direct),abs(Fraction(w)-direct))})
        if kind=='BLENDED_EDGE':
            vals=val['thumb_weight']
            match=[k for k,y in enumerate(vals) if struct.pack('>d',y)==W[2*j+1]]
            met.append({'slot':j,'kind':kind,'raw thumb weight equivalent numeric slots':match})
    out.append({'modelChecks':met,'curve':c,'data':r['data'],'endLimit':t['index'],'counts':a,'hits':hits,'zeroOrNull':sum(not valid(w) for w in W)})
print(json.dumps({'scope':k,'rows':out},sort_keys=True,separators=(',',':')))
