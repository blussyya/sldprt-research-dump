"""Read candidate atom rosters after copied names, without assigning their ownership."""
from bisect import bisect_right
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,struct,sys,zlib
import re
mode,S=sys.argv[1:3]
S=Path(S)
sys.path[:0]=[str(S/x) for x in ('EXP195','EXP170')]
from names import candidates,features_tag
from parameters import keyword

NT=struct.Struct('<4H2I')
U=struct.Struct('<I')
def u(b,x):return U.unpack_from(b,x)[0]
def short(x):return 0x8000<=x<65535
def counted(b,p,z):
    if p<0 or p+4>z:return None
    n=u(b,p)
    if not 4<=n<=128 or p+4+4*n>z:return None
    words=struct.unpack_from(f'<{n}I',b,p+4)
    if len(set(words))!=n or min(words)<100 or max(words)>1000000:return None
    return words

C=Counter()
R=[]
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
        for m in re.finditer(rb'(?=\x00{14}[\x04-\x80]\x00\x00\x00)',b):
            a=m.start()-4
            k=bisect_right(ps,a)
            if a>=16 and k<len(ps) and 40<=ps[k]-a<=780:
                wins.append((a,ps[k]))
    C['wins']+=len(wins)
    for a,z in wins:
        if z-a<40 or a<16 or b[a+4:a+18]!=bytes(14):continue
        names=NT.unpack_from(b,a-16)
        if not short(names[0]) or names[1] or not short(names[2]) or not (0<names[3]<32768 and 0<names[4]<65536 and 700000000<=names[5]<=2200000000):
            continue
        p=a+18
        words=counted(b,p,z)
        if not words:continue
        k=bisect_right(ps,a)-1
        if k<1 or k+1>=len(NS) or NS[k+1][0]!=z:continue
        C['fullCandidates']+=1
        shifted=[d for d in (-4,-2,2,4) if counted(b,p+d,z)]
        R.append(dict(file=h,index=i,code=c,start=a,end=z,at=p,values=words,names=names[4:],
                      before=NS[k-1][1],owner=NS[k][1],after=NS[k+1][1],shifted=shifted,rfSHA256=sha256(b).hexdigest()))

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
    import base64
    for line in sys.stdin:
        h,i,c,b,k=json.loads(line)
        audit(h,base64.b64decode(b),i,c,None,base64.b64decode(k))
else:
    root,scope=map(Path,sys.argv[3:])
    A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    W=defaultdict(lambda:defaultdict(list))
    for row in json.loads(scope.read_text()):
        if (row['left'],row['right'])==('copiedNamingLink.savedSecond','feature.name'):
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
