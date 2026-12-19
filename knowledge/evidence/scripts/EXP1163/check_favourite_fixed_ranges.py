"""Find repeated fields between checked favourite anchors."""
from bisect import bisect_left
from collections import Counter, defaultdict
import gzip
import json
import lzma
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (183,271,336)]
from arrays import inputs
from post_favourite_settings import IDENTITY, WIDE_EMPTY, literal_class
from display_handle_repeats import short, strings

M=re.compile(re.escape(WIDE_EMPTY)*4)
S=re.compile(rb'\xff\xfe\xff')
WORD=struct.Struct('<I')
PRE=bytes.fromhex('00000000ffffffff')
T=struct.Struct('<dIH')
C=struct.Struct('<6d')


def bridge(b, marker, points):
    hits=[]
    for offset in (282,310):
        z=marker-offset
        for q in points[bisect_left(points,z-2048):bisect_left(points,z-3)]:
            v=strings(b,q)
            if v is not None and v[-1]==z:
                hits.append((q,z))
    return hits


def framed(b,x,c):
    t=x-10
    if t<0 or x+374>len(b) or not short(b,t) or b[t+2:x]!=PRE:
        return False
    offsets=[198,202,206,210,306,310]+([326]if c>=9000 else [])+([370]if c>=11000 else [])
    return (b[x+70:x+142]==IDENTITY and b[x+20:x+28]==b[x+36:x+44]
            and all(b[x+k:x+k+4]==WIDE_EMPTY for k in offsets))


def fields(b,x):
    proof=[]
    if b[x+44:x+56]==bytes(12):
        proof.append((44,56,'run12Zero'))
    if T.unpack_from(b,x+56)==(-25.,1,0):
        proof.extend(((56,64,'negative25F64Unknown'),(64,70,'oneThenShortZero')))
    if WORD.unpack_from(b,x+142)[0]==1:
        proof.extend(((142,146,'wordOne'),(146,150,'followingWordUnknown')))
    if C.unpack_from(b,x+150)==(0.,0.,0.,1.,0.,1.):
        proof.append((150,198,'sixFixedF64Unknown'))
    if b[x+214:x+222]==PRE:
        proof.append((214,222,'zeroThenMinusOne'))
    if b[x+238:x+254]==bytes(16):
        proof.extend(((222,238,'fourWordsUnknown'),(238,254,'run16Zero')))
    if b[x+254:x+270]==struct.pack('<4I',1,1,0,0):
        proof.append((254,270,'twoOnesTwoZeros'))
    flag=WORD.unpack_from(b,x+270)[0]
    if flag in (0,1):
        proof.append((270,274,'binaryWordUnknown'))
    if b[x+274:x+306]==bytes(32):
        proof.append((274,306,'run32Zero'))
    return proof,flag


def original_scopes():
    g=defaultdict(set)
    for n,key in ((707,'original-witnesses'),(709,'original-new-witnesses')):
        u=lzma.decompress((BASE/f'EXP{n}'/(key+'.json.xz')).read_bytes())
        for r in json.loads(u)['rows']:
            if (n==707 and (r[12] or r[13])) or (n==709 and r[12]):
                g[r[0],r[1]].add(r[10])
    for n in (336,358):
        source=json.loads(gzip.decompress((BASE/f'EXP{n}'/'ranges.json.gz').read_bytes()))
        for d,i,c,a,*_ in source:
            g[d[:8],i].add(a if n==336 else a+10)
    return g


def main(root,maps,kind,summary,result):
    old=original_scopes() if kind=='original'else {}
    counts=Counter()
    label=Counter()
    proofs=[]
    codes=Counter()
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if c<7000:continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            b,i=s['data'],s['id']
            prior=old.pop((d[:8],i),())if kind=='original'else ()
            if kind=='original'and not prior:
                continue
            points=[m.start()for m in S.finditer(b)]
            candidates=sorted(prior)if prior else [m.start()-198 for m in M.finditer(b)]
            for x in candidates:
                counts['candidates']+=1
                if not framed(b,x,c):
                    continue
                if literal_class(b,x+142,x+306):
                    counts['nestedLiteralClass']+=1
                    continue
                bridgeHit=bridge(b,x-10,points)
                if not bridgeHit:
                    counts['noReadPrecedingStrings']+=1
                    continue
                counts['acceptedAnchor']+=1
                counts['multipleStringBridges']+=len(bridgeHit)>1
                counts['matchedShiftedAnchor']+=sum(framed(b,x+j,c)for j in (-4,-2,2,4))
                pieces,flag=fields(b,x)
                if flag in (0,1):counts['binaryValue:'+str(flag)]+=1
                codes[c]+=1
                for a,z,k in pieces:label[k]+=1
                proofs.append([d[:8],i,c,x,flag,pieces])
    assert not old
    proof=json.dumps(sorted(proofs),separators=(',',':')).encode()
    result.write_bytes(lzma.compress(proof))
    summary.write_text(json.dumps(dict(counts=counts,byCode=codes,byField=label),indent=1,sort_keys=True)+'\n')


if __name__=='__main__':
    root,maps,kind,count,proof=sys.argv[1:]
    main(Path(root),Path(maps),kind,Path(count),Path(proof))
