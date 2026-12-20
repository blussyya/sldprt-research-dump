"""Close local naming-class slots before reading the candidate suffix."""
from collections import Counter, defaultdict
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import sys
import zlib

S,ROOT,SCOPE=map(Path,sys.argv[1:4])
sys.path.insert(0,str(S/'EXP330'))
from external_document_spans import declaration,read
A=declaration('moEndFaceSurfIdRep_c')
B=declaration('moFromSktEntSurfIdRep_c')
FR=declaration('moFR_c')
ERR=(AssertionError,IndexError,struct.error,ValueError,UnicodeError)
W=struct.Struct('<H')
H=struct.Struct('<4H2I')

def w(b,a):return W.unpack_from(b,a)[0]
def short(n):return 0x8000<=n<65535

def frames(b,c):
    for h in re.finditer(re.escape(A),b):
        t=h.end();p=t+2+len(FR)
        if t+2>len(b)or w(b,t) or not b.startswith(FR,t+2):
            continue
        try:
            assert short(w(b,p))and 0<w(b,p+2)<0x7fff and 0<w(b,p+4)<0x7fff
            refs,bodyN,_,_,_,z,_=read(b,p+2,c)
            assert not bodyN and [v[1]-v[0]for v in refs]==[2,2]
            n=z+12
            for suffix in (16,18):
                a=n+suffix
                if (suffix==18 and w(b,a-2)!=0)or not b.startswith(B,a):
                    continue
                x=a+len(B)
                ctx,fr,doc=struct.unpack_from('<3H',b,x)
                if ctx or not short(fr)or not 0<doc<0x7fff or doc!=(fr&0x7fff)+2:
                    continue
                a0,b0=fr-2,fr+3
                if w(b,x+18)!=b0:
                    continue
                yield [h.start(),a,fr,doc,a0,b0]
        except ERR:
            continue

def scope(path):
    rows=defaultdict(lambda:defaultdict(list))
    for r in json.loads(path.read_text()):
        if r['left']!='copiedNamingLink.savedSecond':
            continue
        if r['right'] not in ('topologyReference.shortTag','topologyComponent.innerTag'):
            continue
        for h,i,c,a,z in r['rows']:
            rows[h][i].append([a,z,r['right']])
    return rows

def stream(raw,spans,table,i):
    out=bytearray()
    pieces=[]
    for a,z,k,*args in spans:
        if not args or args[0]!=i:
            continue
        if k=='deflate':
            pieces.append([0,zlib.decompress(raw[a:z],-15)])
        if k in ('stream','miniStream'):
            pieces.append([args[1],raw[a:z]])
    for p,v in sorted(pieces):
        assert len(out)==p
        out.extend(v)
    assert len(out)==table[i][1]
    return bytes(out)

targets=scope(SCOPE)
atlas=json.loads(lzma.decompress((S/'EXP186/atlas.json.xz').read_bytes()))
proof=[]
C=Counter()
corpus=[]
for f in ROOT.rglob('*'):
    if f.suffix.lower()!='.sldprt'or 'not-a-part'in f.parts or '.git'in f.parts:
        continue
    raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
    g=targets.pop(h,None)
    if not g:
        continue
    c,_,_,spans,table=atlas[h]
    for i,rows in g.items():
        b=stream(raw,spans,table,i)
        f=list(frames(b,c))
        if f:
            corpus.append([h,i,c,f])
        C['frames']+=len(f)
        C['streamsWithFrames']+=bool(f)
        for a,z,r in rows:
            C['gaps']+=1
            if a<16 or z-a<4:
                continue
            t,ctx,fr,doc,owner,t0=H.unpack_from(b,a-16)
            if not short(t) or ctx or not short(fr)or not 0<doc<0x7fff:
                continue
            pos=[]
            for e,g,fr0,doc0,ed,sk in f:
                if doc==doc0 and fr==fr0 and a-16>g and t in (ed,sk):
                    pos.append([e,g,1 if t==sk else 2])
            if len({k[2]for k in pos})!=1:
                continue
            [width]={k[2]for k in pos}
            if a+4*width>z:
                continue
            chosen=[k for k in pos if k[2]==width]
            C['matchedClass']+=1
            C['oneWord']+=width==1
            C['twoWord']+=width==2
            shifts=[j for j in (-4,-2,0,2,4) if 0<=a+j and a+j+4*width<=z]
            vals=[struct.unpack_from('<'+'i'*width,b,a+j)for j in shifts]
            proof.append(dict(file=h,index=i,code=c,start=a,end=z,precedingClass=chosen[-1],
                 role='sketch'if width==1 else 'endFace',width=width,right=r,owner=owner,second=t0,rfSHA256=hashlib.sha256(b).hexdigest(),shifts=shifts,words=vals))
assert not targets
print(json.dumps(dict(counts=C,records=sorted(proof,key=lambda x:(x['file'],x['index'],x['start'])),frames=sorted(corpus)),
                   sort_keys=True,separators=(',',':')))
