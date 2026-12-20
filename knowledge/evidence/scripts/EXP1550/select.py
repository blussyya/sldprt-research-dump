"""Read nested part-plane frames after copied native names."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,math,re,struct,sys,zlib

mode,S=sys.argv[1:3]
S=Path(S)
sys.path[:0]=[str(S/x) for x in ('EXP225','EXP195','EXP170')]
from names import candidates,features_tag
from parameters import keyword
from placements import planes

U=struct.Struct('<I')
H=struct.Struct('<H')
D=struct.Struct('<d')
V=struct.Struct('<3d')
ROT=struct.Struct('<9d')
SENT=b'\xff'*16
MARK=struct.pack('<2i',-12345,-12345)
SHORT=lambda n:0x8000<=n<65535
C=Counter()
R=[]
def u(b,p):return U.unpack_from(b,p)[0]
def w(b,p):return H.unpack_from(b,p)[0]
def root(b,p,end,save):
    if not (p>=4 and p+271<=end and SHORT(w(b,p-49)) and SHORT(w(b,p-47)) and SHORT(w(b,p-45))):return None
    if not (b.startswith(SENT,p) and b[p+16:p+24]==bytes(8) and b[p+32:p+38]==bytes(6) and u(b,p+38)==1
            and b[p+42:p+46]==bytes(4) and 0<w(b,p+46)<32767 and b[p+48:p+62]==bytes(14)):return None
    ident,stamp=struct.unpack_from('<2I',b,p+24)
    if not (0<ident<65536 and 700000000<=stamp<=2200000000):return None
    if not b.startswith(MARK,p+62) or b[p+70:p+74]!=bytes(4) or u(b,p+74)!=save:return None
    origin=V.unpack_from(b,p+118)
    if b[p+142:p+150]!=bytes(8) or D.unpack_from(b,p+150)[0]!=1 or b[p+158:p+166]!=bytes(8) or b[p+166]!=1:return None
    R=ROT.unpack_from(b,p+167);trans=V.unpack_from(b,p+239)
    if not all(math.isfinite(x) for x in origin+R+trans) or D.unpack_from(b,p+263)[0]!=1:return None
    if math.hypot(*origin)<1e-7:return None
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    axes=tuple(R[i::3]for i in range(3))
    if max(abs(dot(axes[i],axes[j])-(i==j)) for i in range(3)for j in range(3))>1e-12:return None
    if max(abs(t+dot(a,origin)) for a,t in zip(axes,trans))>1e-12:return None
    return ident,stamp

def audit(h,b,i,c,wins,kw,lw=None,scope=None):
    C['streams']+=1
    L={}
    if lw:
        try:L=planes(dict(data=lw),c)
        except (ValueError,AssertionError,IndexError,struct.error,UnicodeError):C['LWRefused']+=1
    try:
        key=keyword(dict(data=kw,type='KeyWords',parts=[]))[0]
        NS=sorted((p,j) for p,_,j,n in candidates(b,features_tag(b)) if (j,n) in key)
    except (ValueError,AssertionError,IndexError,struct.error,UnicodeError):
        C['keywordRefused']+=1
        return
    ps=[a for a,_ in NS]
    if wins is None:wins=[(0,len(b))]
    for a,end in wins:
        C['wins']+=1
        for x in re.finditer(re.escape(SENT),b[a:end]):
            p=a+x.start()
            v=root(b,p,end,c)
            if not v:continue
            k=bisect_right(ps,p)-1
            if k<0 or k+1==len(NS):continue
            if not any(j==v[0] and off<p for off,j in NS):continue
            C['fullCandidates']+=1
            offsets=[p+24,p+28,p+118,p+167,p+239]
            rr=dict(file=h,index=i,code=c,start=a,end=end,at=p,source=v,owner=NS[k][1],after=NS[k+1][1],
                    offsets=offsets,rfSHA256=sha256(b).hexdigest())
            if lw is not None:
                plane=L.get(v[0])
                rr['config'],rr['lwIndex']=scope
                rr['sameIdLW']=plane is not None
                if plane is not None:
                    sig=[V.pack(*plane[0]),ROT.pack(*plane[2]),V.pack(*plane[3])]
                    C['sameIdLW']+=1
                    rr['exact']=[b[q:q+len(t)]==t for q,t in zip(offsets[2:],sig)]
                    rr['componentResiduals']=[max(abs(x-y) for x,y in zip(struct.unpack_from('<'+'d'*(len(t)//8),b,q),
                                          struct.unpack('<'+'d'*(len(t)//8),t))) for q,t in zip(offsets[2:],sig)]
                    rr['signedZeroDifferences']=[[q+k for k in range(0,len(t),8)
                                                if b[q+k:q+k+8]!=t[k:k+8] and D.unpack_from(b,q+k)[0]==D.unpack_from(t,k)[0]==0]
                                               for q,t in zip(offsets[2:],sig)]
                    rr['namedFootprintShift']=[sum(b[q+d:q+d+len(t)]==t for q,t in zip(offsets[2:],sig)) for d in (-4,-2,2,4)]
                    rr['shiftedSelectorMatch']=[u(b,offsets[0]+d)==v[0] for d in (-4,-2,2,4)]
                    rr['otherPlaneAliases']=[k for k,w0 in L.items() if k!=v[0] and all(t==pack.pack(*w0[slot])
                        for t,pack,slot in zip(sig,(V,ROT,V),(0,2,3)))]
                    rr['rotationNormalSame']=(ROT.unpack(sig[1])[2::3]==plane[1])
                    C['exactLWTuple']+=all(rr['exact'])
            R.append(rr)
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

if mode in ('net','direct'):
    W=defaultdict(list)
    if mode=='direct':
        for row in json.loads(Path(sys.argv[3]).read_text()):
            for h,i,c,a,z in row['rows']:W[h,i].append((a,z))
    for line in sys.stdin:
        h,i,c,config,j,b,lw,k=json.loads(line)
        if mode=='direct' and (h,i) not in W:continue
        audit(h,base64.b64decode(b),i,c,W.get((h,i)),base64.b64decode(k),base64.b64decode(lw),(config,j))
else:
    rootdir,scope=map(Path,sys.argv[3:])
    A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    W=defaultdict(lambda:defaultdict(list))
    for row in json.loads(scope.read_text()):
        if (row['left'],row['right'])==('checkedCopiedName.nativeWord7','feature.name'):
            for h,i,c,a,z in row['rows']:W[h][i].append((a,z))
    for f in rootdir.rglob('*'):
        if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
        raw=f.read_bytes();h=sha256(raw).hexdigest()
        if h not in W:continue
        c,_,_,p,T=A[h];ww=W.pop(h)
        ks=[k for k,g in enumerate(T) if g[0]=='KeyWords']
        if len(ks)!=1:
            C['winsWithoutOrdinaryKeyword']+=sum(map(len,ww.values()))
            continue
        j,=ks;key=extract(raw,p,j,T[j][1])
        for i,wins in ww.items():
            assert T[i][0]=='Config-N-ResolvedFeatures'
            audit(h,extract(raw,p,i,T[i][1]),i,c,wins,key)
    assert not W
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda q:(q['file'],q['index'],q['start']))),sort_keys=True,separators=(',',':')))
