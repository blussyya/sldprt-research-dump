"""Read the release-side fillet selection and check its named source edges."""
import base64
from collections import Counter,defaultdict
from hashlib import sha256
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys
import zlib

mode,S= sys.argv[1:3]
S=Path(S)
sys.path[:0]=[str(S/'EXP195'),str(S/'EXP170')]
from names import candidates,features_tag
from parameters import keyword,short as named_parameters

codeTag=lambda s:struct.pack('<3H',65535,1,len(s))+s
F=codeTag(b'Fillet_c')
ITEM=codeTag(b'edgeRadiusObject_c')
RELEASE=bytes.fromhex('ffff000003ffffffff00000000000080bf')
SENT=struct.pack('<2d',1e100,1e100)
U=struct.Struct('<H')
I=struct.Struct('<I')
D=struct.Struct('<d')
W=struct.Struct('<4H2I')
u=lambda b,j:U.unpack_from(b,j)[0]
i32=lambda b,j:I.unpack_from(b,j)[0]
short=lambda n:0x8000<=n<0xffff
C=Counter()
OUT=[]

def groups(b,a,z):
    for m in re.finditer(re.escape(ITEM),b[max(0,z-180):z]):
        k=max(0,z-180)+m.start()
        if not a<=k or b.find(RELEASE,k+len(ITEM),z)<0 or not b.startswith(RELEASE,z-30) and b.rfind(RELEASE,k,z)<z-40:
            continue
        C['literalNearRelease']+=1
        nf=b.rfind(F,max(0,a-1600),a)
        if nf<0:continue
        L,one=struct.unpack_from('<2H',b,k-4)
        if not short(L) or one!=1:continue
        for w in (144,148):
            for d in range(24,85,2):
                p=k-d-4*w
                if p<a+4 or struct.unpack_from('<2H',b,p-4)!=(L,4):continue
                t,t2=u(b,p),u(b,p+2)
                if not (short(t) and short(t2)):continue
                offsets=[p+w*j for j in range(4)]
                rows=[]
                for q in offsets:
                    if struct.unpack_from('<3H',b,q)!=(t,t2,2) or b[q+6:q+11]!=bytes.fromhex('0000400000'):
                        break
                    if b[q+15:q+47]!=bytes(32) or b[q+47:q+63]!=bytes([255])*16 or b[q+w-62:q+w]!=bytes(62):
                        break
                    v=u(b,q+w-64)
                    if not 0<v<0x8000:break
                    rows.append((q+w-64,v))
                if len(rows)!=4 or len({u0 for _,u0 in rows})!=4:continue
                if not all(x-y==9 for (_,x),(_,y) in zip(rows,rows[1:])):continue
                refs=[]
                for x in range(max(nf,a-700),a-118):
                    if not (short(u(b,x)) and b[x+2:x+18]==bytes.fromhex('01000000000000000400000000030000') and b[x+22:x+38]==SENT):continue
                    if not all(short(u(b,x+p)) for p in (40,60,80,104)):continue
                    h1,h2=[W.unpack_from(b,x+p) for p in (40,60)]
                    if h1[:6]!=h2[:6] or h1[1] or not 700000000<=h1[5]<=2200000000:continue
                    leaf=[i32(b,x+p) for p in (56,76)]
                    refs.append((x,h1[4],h1[5],leaf))
                if len(refs)!=4 or len({(r[1],r[2]) for r in refs})!=1 or any(y[0]-x[0]!=136 for x,y in zip(refs,refs[1:])):continue
                C['selectedFamily']+=1
                C['shiftedLists']+=sum(struct.unpack_from('<2H',b,p-4+s)==(L,4) and u(b,p+s)==t for s in (-4,-2,2,4))
                duplicates=[]
                for q,val in rows:
                    # A later component uses the same archive reference; match the explicit fixed-width envelope.
                    pp=q-w+64
                    for y in range(z,min(z+2200,len(b)-w)):
                        if b[y:y+6]==b[pp:pp+6] and b[y+15:y+w]==b[pp+15:pp+w]:
                            duplicates.append([q,y+w-64])
                yield dict(filletAt=nf,selectionAt=p-4,width=w,radiusAt=k,radiusEnd=k+len(ITEM),edges=rows,inputTrees=refs,referenceCopies=duplicates)

def audit(h,i,c,b,wins,roles=None):
    for a,z in wins:
        C['windows']+=1
        for row in groups(b,a,z):
            row.update(file=h,index=i,code=c,start=a,end=z)
            if roles:
                items,labels=roles if roles else ({},{})
                named=[(p,l,name) for p,_,l,name in candidates(b,features_tag(b)) if (l,name) in items and row['filletAt']<p<row['filletAt']+41]
                row['keywordFillet']=[(p,l) for p,l,_ in named]
                row['keywordNamedD1Count']=sum(len(labels.get('D1@'+name,())) for _,_,name in named)
                j=z
                matches=[]
                for p in range(j,min(j+650,len(b)-40)):
                    if not b.startswith(bytes.fromhex('fffeff0244003100'),p):continue
                    q=p+30
                    if list(named_parameters(b,u(b,p-2),c)).count((p-2,p+8,q,'D1'))!=1:continue
                    x=D.unpack_from(b,q)[0]
                    if math.isfinite(x) and 1e-6<=x<=1:
                        matches.append([p,q,x,[D.unpack_from(b,q+d)[0]==x for d in (-4,-2,2,4)]])
                row['radiusCandidates']=matches
            OUT.append(row)

if mode=='net':
    for l in sys.stdin:
        h,i,c,v=json.loads(l)
        b=base64.b64decode(v)
        if ITEM not in b:continue
        C['streamsWithLiteral']+=1
        wins=[]
        for m in re.finditer(re.escape(ITEM),b):
            p=b.find(RELEASE,m.end(),m.end()+95)
            if p!=-1 and p+29<=len(b):wins.append((max(0,m.start()-700),p+29))
        audit(h,i,c,b,wins)
else:
    sys.path.insert(0,str((S/'EXP1519').resolve()))
    from frame import extract
    ROOT,SCOPE=map(Path,sys.argv[3:])
    A=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
    lens=defaultdict(lambda:defaultdict(list))
    for p in json.loads(SCOPE.read_text()):
        for h,i,c,a,z in p['rows']:lens[h][i].append((a,z))
    for f in ROOT.rglob('*'):
        if f.suffix.lower()!='.sldprt' or 'not-a-part'in f.parts:continue
        raw=f.read_bytes();h=sha256(raw).hexdigest()
        if h not in lens:continue
        c,_,_,spans,T=A[h];cfg=lens.pop(h)
        roles={}
        if h.startswith('300d7f07'):
            k,= [n for n,q in enumerate(T) if q[0] not in ('KeyWords__ZLB',) and q[0]=='KeyWords']
            roles=keyword(dict(type=T[k][0],data=extract(raw,spans,k,T[k][1]),parts=[]))
        for i,ww in cfg.items():
            assert T[i][0]=='Config-N-ResolvedFeatures'
            audit(h,i,c,extract(raw,spans,i,T[i][1]),ww,roles)
    assert not lens
print(json.dumps(dict(counts=C,rows=sorted(OUT,key=lambda x:(x['file'],x['index'],x['start']))),sort_keys=True,separators=(',',':')))
