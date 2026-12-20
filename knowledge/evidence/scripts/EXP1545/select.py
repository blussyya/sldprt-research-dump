"""Locate repeated body atom candidates in bounded component lists."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,lzma,re,struct,sys,zlib

mode,S=sys.argv[1:3]
S=Path(S)
sys.path[:0]=[str(S/x) for x in ('EXP195','EXP170')]
from names import candidates,features_tag
from parameters import keyword

U=struct.Struct('<I')
H=struct.Struct('<H')
NT=struct.Struct('<4H2I')
BODY=bytes.fromhex('02000000000000')
SENT=bytes([255])*16
KWEMPTY=b'\xff\xfe\xff'
u=lambda b,x:U.unpack_from(b,x)[0]
w=lambda b,x:H.unpack_from(b,x)[0]
short=lambda x:0x8000<=x<65535
C=Counter()
R=[]

def frame(b,p,width,atom):
    return (p+width<=len(b) and short(w(b,p)) and short(w(b,p+2)) and b.startswith(BODY,p+4)
            and u(b,p+11)==atom and b[p+15:p+47]==bytes(32) and b.startswith(SENT,p+47)
            and b[p+width-62:p+width]==bytes(62) and 0<w(b,p+width-64)<32767)

def trailer(b,p):
    if p<4 or p+63>len(b):return None
    if not (short(w(b,p)) and short(w(b,p+2)) and b.startswith(BODY,p+4) and b.startswith(SENT,p+47)):
        return None
    atom=u(b,p+11)
    if not 100<=atom<1000000 or u(b,p+15)!=atom:return None
    if not short(w(b,p-4)) or w(b,p-2)!=1:return None
    return atom

def audit(h,b,i,c,wins,kw):
    C['streams']+=1
    try:
        key=keyword(dict(data=kw,type='KeyWords',parts=[]))[0]
        NS=sorted((p,j) for p,_,j,n in candidates(b,features_tag(b)) if (j,n) in key)
    except (ValueError,AssertionError,IndexError,struct.error,UnicodeError):
        C['keywordRefused']+=1
        return
    ps=[a for a,_ in NS]
    if wins is None:
        wins=[]
        for m in re.finditer(re.escape(SENT),b):
            end=m.start()-45
            if not trailer(b,end-2):continue
            for j in range(max(16,end-1100),end-290):
                if b[j:j+4] not in (bytes(4),b'\x01\0\0\0'):continue
                owner=NT.unpack_from(b,j-16)
                if short(owner[0]) and not owner[1] and short(owner[2]) and 0<owner[3]<32768 and 700000000<=owner[5]<=2200000000:
                    wins.append((j,end))
    C['wins']+=len(wins)
    for a,end in wins:
        if end-a<300 or a<16:continue
        atom=trailer(b,end-2)
        if atom is None:continue
        name=NT.unpack_from(b,a-16)
        if not (short(name[0]) and not name[1] and short(name[2]) and 0<name[3]<32768 and 700000000<=name[5]<=2200000000):continue
        k=bisect_right(ps,a)-1
        if k<0 or not 0<u(b,a)<2048:continue
        for width in (144,148):
            q=end-6-width
            if q<a or not frame(b,q,width,atom):continue
            tag,inner=w(b,q),w(b,q+2)
            vals=[]
            while q>=a and frame(b,q,width,atom) and (w(b,q),w(b,q+2))==(tag,inner):
                vals.append(q)
                q-=width
            starts=vals[::-1]
            if len(starts)<2:continue
            words=[w(b,x+width-64) for x in starts]
            if any(x-y!=9 for x,y in zip(words,words[1:])):continue
            C['fullCandidates']+=1
            offsets=[q+11 for q in starts]
            shift=[sum(u(b,q+d)==atom for q in offsets) for d in (-4,-2,2,4)]
            R.append(dict(file=h,index=i,code=c,start=a,end=end,atom=atom,components=starts,
                          alias=[end+9,end+13],offsets=offsets,scalars=[u(b,q)for q in offsets],
                          shifts=shift,slots=words,name=[name[4],name[5],u(b,a)],owner=NS[k][1],
                          previous=NS[k-1][1] if k else None,following=NS[k+1][1] if k+1<len(NS) else None,
                          rfSHA256=sha256(b).hexdigest()))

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
    for line in sys.stdin:
        h,i,c,b,k=json.loads(line)
        audit(h,base64.b64decode(b),i,c,None,base64.b64decode(k))
else:
    root,scope=map(Path,sys.argv[3:])
    A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    W=defaultdict(lambda:defaultdict(list))
    for row in json.loads(scope.read_text()):
        if (row['left'],row['right'])==('copiedNamingLink.savedSecond','topologyComponent.innerTag'):
            for h,i,c,a,z in row['rows']:W[h][i].append((a,z))
    for f in root.rglob('*'):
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
