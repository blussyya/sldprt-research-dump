"""EXP-575. Read the rest of the long style record at checked font bounds."""
import hashlib
import json
import lzma
import math
import struct
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,550,573)]
from arrays import inputs
from dimension_style_tails import ENV,REL,fonts
from long_style_scalars import D,Q,SIGN,trial

OFFSETS=(458,482,514,546,578,670,742,758)
TAIL=struct.pack('<4d',.0025,.0085,.0085,.0085)


def pair(b,a):
    x=Q.unpack_from(b,a)[0]
    y=Q.unpack_from(b,a+8)[0]
    v=D.unpack_from(b,a)[0]
    if math.isfinite(v) and 0<=v<=1 and x^SIGN==y:
        return x


def ranges(p,q,ps,tail):
    a=p+442
    result=[[a,a+8,'repeatOfScalar98'],[a+8,a+16,'laterScalarF64Unknown']]
    last=a+16
    for x in ps:
        if p+x>last:
            result.append([last,p+x,'laterMiddleUnknown'])
        result.extend([[p+x,p+x+8,'laterPositiveF64Unknown'],
                       [p+x+8,p+x+16,'laterNegativeF64Unknown']])
        last=p+x+16
    if tail:
        result.append([last,q-84,'laterMiddleUnknown'])
        for j in range(4):
            a=q-84+8*j
            result.append([a,a+8,'fontRelativeScalarConstant'])
        result.append([q-52,q,'beforeFollowingFontUnknown'])
    return result


def main(root,maps,target):
    counts=Counter()
    check=defaultdict(Counter)
    by_width=defaultdict(Counter)
    spans=[]
    trailing=Counter()
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            a=b.find(REL)
            z=b.find(ENV,a+len(REL))
            if a<0 or z<a:
                continue
            seq=list(fonts(b,a+len(REL),z,68 if c>=17000 else 64))
            for (_,p),(q,_) in zip(seq,seq[1:]):
                if not trial(b,p,q):
                    continue
                counts['checked']+=1
                cat=by_width[q-p]
                cat['checked']+=1
                counts['copies98To442']+=b[p+98:p+106]==b[p+442:p+450]
                counts['copies214To450']+=b[p+214:p+222]==b[p+450:p+458]
                ps=[]
                for x in OFFSETS:
                    if p+x+18>q:
                        continue
                    t=check[x]
                    t['candidates']+=1
                    y=pair(b,p+x)
                    if y is None:
                        continue
                    ps.append(x)
                    t['equalOppositeSign']+=1
                    t['signedZeroPair']+=y==0
                    t['sameAsFirstLaterPair']+=y==Q.unpack_from(b,p+458)[0]
                    for j in (-2,2):
                        t['oppositeAtShift'+str(j)]+=Q.unpack_from(b,p+x+8+j)[0]==(y^SIGN)
                found=q-p in (992,996,1000,1004) and b[q-84:q-52]==TAIL and len(ps)==len(OFFSETS)
                cat['closedToFollowingFont']+=found
                if found:
                    counts['closedToFollowingFont']+=1
                    trailing[b[q-2:q].hex()]+=1
                    for j in (-2,2):
                        counts['tailConstantShift'+str(j)]+=b[q-84+j:q-52+j]==TAIL
                if ps[:5]==list(OFFSETS[:5]) and b[p+98:p+106]==b[p+442:p+450]:
                    spans.append([d,s['id'],ranges(p,q,ps,found)])
    raw=json.dumps(sorted(spans),separators=(',',':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,pairs=check,byWidth=by_width,tailWords=trailing,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
