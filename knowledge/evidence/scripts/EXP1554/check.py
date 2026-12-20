"""Compare the saved trailing angular directions with the earlier measured rays."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,math,struct,sys,zlib

mode,S=sys.argv[1:3]
S=Path(S)
V=struct.Struct('<3d')
D=struct.Struct('<d')
EPS=1e-9
EMPTY=b'\xff\xfe\xff\x00'
IDENTITY=struct.pack('<9d',1,0,0,0,1,0,0,0,1)
ONE=D.pack(1.)
def load(p):return json.loads(lzma.decompress((S/p).read_bytes()))
T={(x['file'],x['stream'],x['end']):x for x in load('EXP1244/'+mode+'-affine.json.xz')['rows'] if x['kind']=='tail'}
F={(x['file'],x['stream'],x['end']+236):x for x in load('EXP1208/'+mode+'-angular-rays.json.xz')['rows']}
Q=defaultdict(list)
C=Counter()
R=[]
def direction(p):return tuple(x/math.hypot(*p) for x in p)
def sub(x,y):return tuple(a-b for a,b in zip(x,y))
def minus(p):return tuple(-x for x in p)
def finite(vs):return all(math.isfinite(v) for vs0 in vs for v in vs0)
def mat(x):return V.unpack_from(x,0)
def compare(us,vs):
    return max(math.dist(x,y) for x,y in zip(us,vs))

def audit(h,i,c,b,wins):
    C['streams']+=1
    for a,end in wins:
        C['windows']+=1
        t=T.get((h,i,a));r=F.get((h,i,a))
        if not t or not r:
            C['noPriorIndependentProof']+=1
            continue
        tail=t['start']
        assert tail+228==a and b[tail+84:tail+156]==IDENTITY and b[a-16:a]==EMPTY*4
        assert b[r['end']:r['end']+8]==b[tail-8:tail]
        if c<9000:
            C['shortCodeNotRead']+=1
            continue
        p=a+(157 if c==9000 else 161 if c==10000 else 165)
        if p+48>end or not b.startswith(bytes(4)+bytes([255])*4,a) or b[a+92:a+100]!=EMPTY*2 or b[a+112:a+116]!=EMPTY:
            C['tailGuardRefused']+=1
            continue
        if c>=11000 and b[p-9:p-5]!=EMPTY:
            C['laterCStringGuardRefused']+=1
            continue
        centre=V.unpack_from(b,r['start']+80)
        ends=[V.unpack_from(b,r['start']+d) for d in (56,104)]
        rays=[sub(v,centre) for v in ends]
        if not finite(rays) or min(map(lambda p:math.hypot(*p),rays))<1e-12:
            C['degenerateEarlierRay']+=1
            continue
        U=tuple(map(direction,rays))
        X=[V.unpack_from(b,p+d) for d in (0,24)]
        if not finite(X) or any(x[2]!=0 or abs(math.hypot(*x)-1)>1e-12 for x in X):
            C['invalidPlanarUnits']+=1
            continue
        tests={'normal':compare(U,X),'swapped':compare(U[::-1],X),'opposite':compare(tuple(map(minus,U)),X)}
        for d in (-8,-4,-2,2,4,8):
            W=[V.unpack_from(b,p+d+x) for x in (0,24)]
            tests['shift'+str(d)]=compare(U,W) if finite(W) else None
        C['compared']+=1
        C['fullTurn' if r['fullTurn'] else 'nonFullTurn']+=1
        for k,v in tests.items():
            if v is not None and v<=EPS:C[k]+=1
        norm=[math.hypot(*v)for v in rays]
        extra=[]
        scalars={}
        if p+80<=end:
            lengths=(D.unpack_from(b,p+56)[0],D.unpack_from(b,p+72)[0])
            extra=[abs(x-y) if math.isfinite(x) else None for x,y in zip(lengths,norm)]
            if all(math.isfinite(l) for l in lengths):
                coords=[struct.unpack_from('<2d',b,p+d) for d in (48,64)]
                pairLengths=[math.hypot(*a) for a in coords]
                def reconstruct(k, u, z, sign):
                    x,y=k; ux,uy,uz=u
                    return math.dist(z,(y*ux-sign*x*uy,y*uy+sign*x*ux,y*uz))
                if finite(coords):
                    reconstruction=[max(reconstruct(k,u,z,sign) for k,u,z in zip(coords,X,rays)) for sign in (1,-1)]
                else:reconstruction=[None,None]
                C['ordinaryBasis']+=reconstruction[0] is not None and reconstruction[0]<=EPS
                C['flippedBasis']+=reconstruction[1] is not None and reconstruction[1]<=EPS
                pairResiduals=[abs(x-y) if math.isfinite(x) else None for x,y in zip(pairLengths,norm)]
                C["hypotEarlierRayMagnitude"]+=all(v is not None and v<=EPS for v in pairResiduals)
                absExtra=[abs(abs(x)-y) for x,y in zip(lengths,norm)]
                signed=[max(math.dist(tuple(w*k for w in u),r)for u,k,r in zip(X,ks,rays))
                        for ks in (lengths,tuple(-k for k in lengths))]
                swapped=max(math.dist(tuple(w*k for w in u),r)for u,k,r in zip(X[::-1],lengths[::-1],rays))
                mixed=[math.dist(tuple(w*k for w in u),r)for u,k,r in zip(X,lengths,rays)]
                C['twoLengthsEqualEarlierRays']+=all(v<=EPS for v in extra)
                C['twoAbsoluteLengthsEqualEarlierRays']+=all(v<=EPS for v in absExtra)
                C['scaledRays']+=signed[0]<=EPS
                C['scaledThenNegatedRays']+=signed[1]<=EPS
                C['scaledSwapped']+=swapped<=EPS
                C['zeroLengths']+=sum(l==0 for l in lengths)
                C['negativeLengths']+=sum(l<0 for l in lengths)
                C['rawTwoLengthBits']+=all(D.pack(l)==D.pack(n) for l,n in zip(lengths,norm))
                C['derivedRayBits']+=all(D.pack(w*k)==D.pack(x) for u,k,r in zip(X,lengths,rays) for w,x in zip(u,r))
                scalars=dict(reconstructionMetres=reconstruction,pairResidualsMetres=pairResiduals,direction=tests['normal']<=EPS,scaleErrorMetres=signed,absResidualsMetres=absExtra,
                    scaledSwapped=swapped,rayErrorsMetres=mixed,negative=[l<0 for l in lengths],
                    negativeLengthControl=sum(abs(-k-n)<=EPS for k,n in zip(lengths,norm)),
                    shiftedLengthControls=[sum(abs(D.unpack_from(b,p+off+d)[0]-norm[j])<=EPS
                        for j,off in enumerate((56,72))) for d in (-4,-2,2,4)])
                C['shiftedLengthControls']+=sum(scalars['shiftedLengthControls'])
        R.append(dict(file=h,stream=i,code=c,start=a,end=end,at=p,earlier=r['start'],
                      fullTurn=r['fullTurn'],test=tests,possibleMagnitudeErrors=extra,magnitudeWitness=scalars))

def extract(raw,spans,i,size):
    chunks=[]
    for a,z,k,*rest in spans:
        if not rest or rest[0]!=i:continue
        if k=='deflate':chunks.append((0,zlib.decompress(raw[a:z],-15)))
        elif k in ('stream','miniStream'):chunks.append((rest[1],raw[a:z]))
    b=bytearray()
    for p,x in sorted(chunks):
        assert len(b)==p
        b.extend(x)
    assert len(b)==size
    return b

if mode=='net':
    for h,i,a in T:Q[h,i].append((a,a+290))
    for line in sys.stdin:
        h,i,c,b,k=json.loads(line)
        spans=Q.pop((h,i),())
        if spans:audit(h,i,c,base64.b64decode(b),spans)
    C['priorNetTailNotRead']=sum(map(len,Q.values()))
else:
    root,scope=map(Path,sys.argv[3:])
    A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    H=defaultdict(lambda:defaultdict(list))
    for row in json.loads(scope.read_text()):
        if (row['left'],row['right'])==('angularDisplayFrame.emptyCStringRun','feature.name'):
            for h,i,c,a,z in row['rows']:H[h][i].append((a,z))
    for f in root.rglob('*'):
        if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
        raw=f.read_bytes();h=sha256(raw).hexdigest()
        if h not in H:continue
        c,_,_,p,S0=A[h];ww=H.pop(h)
        for i,wins in ww.items():
            assert S0[i][0]=='Config-N-ResolvedFeatures'
            audit(h,i,c,extract(raw,p,i,S0[i][1]),wins)
    assert not H
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda q:(q['file'],q['stream'],q['start']))),sort_keys=True,separators=(',',':')))
