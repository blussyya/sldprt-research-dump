import json,struct,sys
from fractions import Fraction as Q
from functools import cache
from math import inf,isfinite,nextafter

@cache
def cell(w):
    x=struct.unpack('>d',bytes.fromhex(w))[0]
    assert isfinite(x)
    a,b=nextafter(x,-inf),nextafter(x,inf)
    assert isfinite(a) and isfinite(b)
    return (Q(a)/2+Q(x)/2,Q(b)/2+Q(x)/2)
def lohi(x):return min(x),max(x)
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def minus(a,b):return a[0]-b[1],a[1]-b[0]
def times(a,b):return lohi([x*y for x in a for y in b])
def square(a):return (0 if a[0]<=0<=a[1] else min(a[0]**2,a[1]**2),max(a[0]**2,a[1]**2))
def dot(a,b):return sum_ranges(times(x,y) for x,y in zip(a,b))
def sum_ranges(seq):
    out=(Q(0),Q(0))
    for x in seq:out=plus(out,x)
    return out
def cross(a,b):return [minus(times(a[(i+1)%3],b[(i+2)%3]),times(a[(i+2)%3],b[(i+1)%3])) for i in range(3)]
def norm(a):return sum_ranges(map(square,a))
def out(a):return 'positive' if a[0]>0 else 'negative' if a[1]<0 else 'overlap'
def comparison(kind,d,x,r):
    if kind=='LINE':return [out(z) for z in cross(d,x)]
    if kind=='PLANE':return [out(dot(d,x))]
    return [out(minus(norm(cross(d,x)),times(square(r),norm(x))))]


from hashlib import sha256
from pathlib import Path
assert sha256(Path(sys.argv[1]).read_bytes()).hexdigest()=="83fd12e84f6022f9000fc60eff90b51cdc777b7690e98941dd67cd59c682000e"
old=json.load(open(sys.argv[1]))
new=json.load(sys.stdin)
r=new['eligible'][0]
records=r.pop('rounding')
assert old==new
def word(w):
    return Q(struct.unpack('>d',bytes.fromhex(w))[0])
def part(row,box):
    transform=cell if box else lambda x:(word(x),word(x))
    p=[transform(w) for w in row['point']]
    o,n,*r=[[transform(w) for w in f] for f in row['fields']]
    d=list(map(minus,p,o))
    if row['kind']=='LINE':
        return cross(d,n)
    if row['kind']=='PLANE':
        return [dot(d,n)]
    radial=minus(norm(cross(d,n)),times(square(r[0][0]),norm(n)))
    return [dot(d,n),radial] if row['kind']=='CIRCLE' else [radial]
rows=[]
for row in records:
    lit=[out(x) for x in part(row,False)]
    whole=[out(x) for x in part(row,True)]
    rows.append([row['p'],row['carrier'],row['kind'],len(row['uses']),lit,whole])


def dec(u):return [word(w) for w in u]
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(t,a):return [t*x for x in a]
def inner(a,b):return sum(a*b for a,b in zip(a,b))
def cx(a,b):return [a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3)]
def projects(p,origin,d):
    v=sub(p,origin)
    return add(origin,mul(inner(v,d)/inner(d,d),d))
def bin_of(v):
    v=abs(v)
    if not v:return None
    p=v.numerator.bit_length()-v.denominator.bit_length()
    return p-(v<Q(2)**p)

# Keep one radical symbolic. Bounds use exact signs, including the equal-squares case.
from dataclasses import dataclass

def build(t,R):
    q=R*R-t*t
    assert q>0
    @dataclass(frozen=True)
    class Elem:
        a: Q
        b: Q=Q(0)
        def __add__(self,v):return Elem(self.a+v.a,self.b+v.b)
        def __neg__(self):return Elem(-self.a,-self.b)
        def __sub__(self,v):return self+-v
        def __mul__(self,v):return Elem(self.a*v.a+q*self.b*v.b,self.a*v.b+self.b*v.a)
        def sign(self):
            a,b=self.a,self.b
            if not a or not b or (a>0)==(b>0):
                v=a or b
                return 1 if v>0 else -1 if v<0 else 0
            d=a*a-q*b*b
            return 0 if not d else (1 if a>0 else -1)*(1 if d>0 else -1)
    return Elem,q

def certificate(records, normalized, fix_secondary=False):
    point={}; carrier={}; secondary={}
    for row in records:
        assert point.setdefault(row['p'],row['point'])==row['point']
        assert carrier.setdefault(row['carrier'],row['fields'])==row['fields']
        assert secondary.setdefault(row['carrier'],row['secondary'])==row['secondary']
    assert all(word(carrier[c][2][0])==word(carrier[98][2][0]) for c in (87,88))
    need=[(9,46,7,'PLANE'),(9,46,89,'LINE')]
    assert all({p for p in ps if p in (9,46)}=={9,46} for ps in [[r['p'] for r in records if r['carrier']==c and r['kind']==k] for _,_,c,k in need])
    R=word(carrier[98][2][0])
    lo,hi=cell(point[9][0]);base=word(point[9][0])
    attempts=[base]+[lo+(hi-lo)*Q(a,256) for a in range(1,256)]
    proofs=[]
    for i,t in enumerate(attempts):
        E,q=build(t,R)
        pts={p:[[w,E(word(w))] for w in ws] for p,ws in point.items()}
        forms={c:[[[w,E(word(w))] for w in vec] for vec in vs] for c,vs in carrier.items()}
        for p in (9,46):
            pts[p][0][1]=E(t);pts[p][1][1]=E(Q(0),Q(-1))
        forms[89][0][0][1]=E(t)
        forms[89][0][1][1]=E(Q(0),Q(-1))
        if normalized:
            forms[7][1][0][1]=E(Q(0),-1/R)
            forms[7][1][1][1]=E(-t/R)
            for c in (80,85):
                forms[c][1][0][1]=E(-t/R)
                forms[c][1][1][1]=E(Q(0),1/R)
        else:
            for c,j,k in ((7,1,1),(80,1,0),(85,1,0)):
                forms[c][j][k][1]=E(Q(0),-t/q)
        secondaryWords={c:[[w,E(word(w))] for w in v] for c,v in secondary.items() if v is not None}
        def signed_dot(a,b):
            return sum((x*y for x,y in zip(a,b)),E(Q(0))).sign()
        if fix_secondary:
            for c,sec in secondaryWords.items():
                d=[e for _,e in forms[c][1]]
                z=[e for _,e in sec]
                if signed_dot(d,z)==0 and signed_dot(z,z)==1 and (sum((v*v for v in z),E(Q(0)))-E(Q(1))).sign()==0:
                    continue
                # For a unit primary axis in the XY plane the horizontal perpendicular
                # and the vertical unit vectors need no new radical.
                if d[2].sign() or (sum((v*v for v in d),E(Q(0)))-E(Q(1))).sign():
                    break
                choices=[[-d[1],d[0],E(Q(0))],[d[1],-d[0],E(Q(0))],[E(Q(0)),E(Q(0)),E(Q(1))],[E(Q(0)),E(Q(0)),E(Q(-1))]]
                for z in choices:
                    if all((v-E(cell(w)[0])).sign()>=0 and (E(cell(w)[1])-v).sign()>=0 for (w,_),v in zip(sec,z)):
                        for f,value in zip(sec,z):f[1]=value
                        break
                else:
                    break
            else:
                assert all(signed_dot([e for _,e in forms[c][1]],[e for _,e in z])==0 for c,z in secondaryWords.items())
                c=None
            if c is not None:continue
        observ=[pair for vec in pts.values() for pair in vec]+[pair for vs in forms.values() for vec in vs for pair in vec]
        if fix_secondary:observ.extend(pair for vec in secondaryWords.values() for pair in vec)
        changed=[]
        interior=True
        for pair in observ:
            w,e=pair
            a,b=cell(w)
            loSign,hiSign=(e-E(a)).sign(),(E(b)-e).sign()
            if loSign<0 or hiSign<0:break
            if (e-E(word(w))).sign():
                changed.append(pair); interior=interior and loSign>0 and hiSign>0
        else:
          def checked():
            uses=[]
            for row in records:
                p=[e for _,e in pts[row['p']]]
                origin,direction,*r=[[e for _,e in z] for z in forms[row['carrier']]]
                k=row['kind']; d=sub(p,origin); cross=cx(d,direction)
                dot=lambda a,b:sum((x*y for x,y in zip(a,b)),E(Q(0)))
                if k=='LINE':
                    eq=cross
                elif k=='PLANE':
                    eq=[dot(d,direction)]
                else:
                    rr=r[0][0]
                    eq=[dot(cross,cross)-rr*rr*dot(direction,direction)]
                    if k=='CIRCLE':eq.append(dot(d,direction))
                uses.append(all(x.sign()==0 for x in eq))
            return uses
          uses=checked()
          if all(uses):
            unit=[]
            nonunit=[]
            for c,record in sorted(forms.items()):
                d=[e for _,e in record[1]]
                target=sum((e*e for e in d),E(Q(0)))-E(Q(1))
                (nonunit if target.sign() else unit).append(c)
            frames={}
            for c,sec in sorted(secondaryWords.items()):
                d=[e for _,e in forms[c][1]]
                z=[e for _,e in sec]
                unitSec=(sum((v*v for v in z),E(Q(0)))-E(Q(1))).sign()==0
                frames[c]=[unitSec,signed_dot(d,z)==0]
            assert len(uses)==36 and interior
            if fix_secondary:assert len(frames)==7 and all(a and b for a,b in frames.values()) and not nonunit
            proofs.append({'attempt':i,'strictInteriorForAllChanged':interior,
                           'sharedScalarWords':len(observ),'changedLatentWords':len(changed),
                           'pointCarrierPairs':len(uses),'unitCarriers':unit,'nonunitCarriers':nonunit,'secondaryAxisUnitAndPerpendicular':frames})
            if len(proofs)==2:
                assert attempts[proofs[0]['attempt']]!=attempts[proofs[1]['attempt']]
                return {'status':'two distinct exact shared in-cell witnesses','checks':proofs}
    return {'status':'fewer than two witnesses in fixed constructive family',
            'attempts':len(attempts),'checks':proofs}

print(json.dumps({'h':r['h'],'baseline':certificate(records,False),
                  'normalized':certificate(records,True),'orthonormalFrames':certificate(records,True,True)},separators=(',',':')))
